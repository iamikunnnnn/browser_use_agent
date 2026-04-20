"""Main PhoneAgent class for orchestrating phone automation."""
import base64
import json
import traceback
from dataclasses import dataclass
from typing import Any, Callable

from selenium import webdriver

from web_agent.actions import ActionHandler
from web_agent.actions.handler import do, finish, parse_action
from web_agent.web_driver import get_DOM
from web_agent.config import get_messages,get_system_prompt

from web_agent.model import ModelClient, ModelConfig
from web_agent.model.client import MessageBuilder
from web_agent.web_driver.operate import create_driver, close_driver, get_window_size,get_DOM


@dataclass
class AgentConfig:
    """
    (行为)：控制智能体的行为参数（最大步数、adb 设备、语言、提示词等）
    """

    max_steps: int = 100
    lang: str = "cn"
    driver:webdriver.Edge = create_driver(window_size=(1920, 1080),user_data_dir=r'C:\Users\WUJIEAI\AppData\Local\Microsoft\Edge\User Data')
    system_prompt: str | None = None
    verbose: bool = True

    def __post_init__(self):
        if self.system_prompt is None:
            self.system_prompt = get_system_prompt(self.lang)


@dataclass
class StepResult:
    """
    (结果):封装“每一步”的结果，方便你用 `step()` 做单步调试/控制。
    """
    success: bool
    finished: bool
    action: dict[str, Any] | None
    thinking: str
    message: str | None = None


class WebAgent:
    """
    agent本体，使用VLM模型来理解屏幕截图并发出操作指令。
    """

    def __init__(
        self,
        model_config: ModelConfig | None = None,
        agent_config: AgentConfig | None = None,
        confirmation_callback: Callable[[str], bool] | None = None, # 敏感操作确认的回调函数(可选)
        takeover_callback: Callable[[str], None] | None = None,  # 接管操作确认的回调函数(可选)
    ):
        self.model_config = model_config or ModelConfig() #
        self.agent_config = agent_config or AgentConfig()

        self.model_client = ModelClient(self.model_config) # 调用模型接口的客户端
        self.action_handler = ActionHandler(
            driver=self.agent_config.driver,
            confirmation_callback=confirmation_callback,
            takeover_callback=takeover_callback,
        )  # 动作执行器

        self._context: list[dict[str, Any]] = [] # 上下文
        self._step_count = 0 # 运行步数技术

    def run(self, task: str) -> str:
        """
        运行代理以完成任务，(操作的起点，此处接受用户的指令)
        task:需要运行的任务的自然语言描述
        """
        self._context = [] # 上下文初始化
        self._step_count = 0

        # 第一次执行用户的指令，此处返回的result的结果即上文的StepResult类
        result = self._execute_step(task, is_first=True)

        # 如果结果返回已完成，此处的result的结果即上文的StepResult类
        if result.finished:
            return result.message or "Task completed"

        # 如果没有完成，则一直循环执行_execute_step直到完成(限制:步数不能超过上限)
        while self._step_count < self.agent_config.max_steps:
            result = self._execute_step(is_first=False)

            if result.finished:
                return result.message or "Task completed"

        return "Max steps reached"

    def step(self, task: str | None = None) -> StepResult:
        """
        执行单个步骤，适用于手动控制或调试，直接单次调用_execute_step()。
        :arg：task：任务描述（仅第一步需要）
        :return:StepResult
        """
        is_first = len(self._context) == 0

        if is_first and not task:
            raise ValueError("Task is required for the first step")

        return self._execute_step(task, is_first)

    def reset(self) -> None:
        """重置智能体状态，上下文和步数计数，用于执行下一个任务"""
        self._context = []
        self._step_count = 0

    def _execute_step(
        self, user_prompt: str | None = None, is_first: bool = False
    ) -> StepResult:
        """执行单个步骤"""
        self._step_count += 1

        self.DOM = get_DOM(self.agent_config.driver)
        self.DOM = MessageBuilder.squeeze_DOM(self.agent_config.driver)

        # 删除当前标签页的target属性避免打开新的标签页
        self.agent_config.driver =MessageBuilder.remove_target(self.agent_config.driver)
        print(self.DOM)
        # 捕获当前屏幕状态
        screenshot = self.agent_config.driver.get_screenshot_as_png()

        # 构建消息加入上下文，若是第一次执行则先添加系统消息，否则不用
        if is_first:
            # 1.加入系统消息
            self._context.append(
                MessageBuilder.create_system_message(self.agent_config.system_prompt)
            )

            # 2.加入用户消息
            self._context.append(
                MessageBuilder.create_user_message(
                    text=user_prompt, DOM=self.DOM,image_base64=base64.b64encode(screenshot).decode("utf-8")
                )
            )

        else:
            # 2.加入用户消息
            self._context.append(
                MessageBuilder.create_user_message(
                    text=user_prompt, DOM=self.DOM,image_base64=base64.b64encode(screenshot).decode("utf-8")
                )
            )

        # 获取模型返回结果，(model_client为接口客户端)
        try:
            msgs = get_messages(self.agent_config.lang)
            print("\n" + "=" * 50)
            print(f"💭 {msgs['thinking']}:")
            print("-" * 50)

            "返回的response主要包含thinking和action两个参数,都是文本，主要是通过client.py的_parse_response来解析的"
            response = self.model_client.request(self._context) # 包含了metadata和action信息

        except Exception as e:
            if self.agent_config.verbose:
                traceback.print_exc()
            return StepResult(
                success=False,
                finished=True,
                action=None,
                thinking="",
                message=f"Model error: {e}",
            )

        try:
            # 返回的action的键包含了metadata（do或finish）和action（提示词写好的动作名）
            '主要是为了把字符串变成可解析的json格式'
            action = parse_action(response.action)
        except ValueError: # 如果解析错误直接构造成finish表示结束
            if self.agent_config.verbose:
                traceback.print_exc()
            action = finish(message=response.action)

        if self.agent_config.verbose:
            # Print thinking process
            print("-" * 50)
            print(f"🎯 {msgs['action']}:")
            print(json.dumps(action, ensure_ascii=False, indent=2))
            print("=" * 50 + "\n")

        # 从上下文中删除图片以节省上下文
        self._context[-1] = MessageBuilder.remove_from_message(self._context[-1])

        self._context[-1] = MessageBuilder.remover_history_DOM(self._context[-1])


        # 将之前解析出的动作输入action_handler.execute进行执行
        try:
            result = self.action_handler.execute(
                action
            )
        except Exception as e:
            if self.agent_config.verbose:
                traceback.print_exc()
            result = self.action_handler.execute(
                finish(message=str(e))
            )

        # 添加LLM回复到上下文
        self._context.append(
            MessageBuilder.create_assistant_message(
                f"<consider>{response.thinking}</consider><answer>{response.action}</answer>"
            )
        )

        # Check if finished
        finished = action.get("_metadata") == "finish" or result.should_finish

        if finished and self.agent_config.verbose:
            msgs = get_messages(self.agent_config.lang)
            print("\n" + "🎉 " + "=" * 48)
            print(
                f"✅ {msgs['task_completed']}: {result.message or action.get('message', msgs['done'])}"
            )
            print("=" * 50 + "\n")

        return StepResult(
            success=result.success,
            finished=finished,
            action=action,
            thinking=response.thinking,
            message=result.message or action.get("message"),
        )

    @property
    def context(self) -> list[dict[str, Any]]:
        """Get the current conversation context."""
        return self._context.copy()

    @property
    def step_count(self) -> int:
        """Get the current step count."""
        return self._step_count
