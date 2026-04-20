"""Action handler for processing AI model outputs - Web Driver version."""

import ast
import logging
import time
from dataclasses import dataclass
from typing import Any, Callable

from selenium import webdriver
from selenium.webdriver.common.keys import Keys
from selenium.webdriver.common.action_chains import ActionChains

from web_agent.web_driver.operate import (
    tap, double_tap, long_press, swipe, back, launch_web, scroll,
    create_driver, close_driver, get_window_size, set_window_size,input_text,home
)
from web_agent.config.timing import TIMING_CONFIG


@dataclass
class ActionResult:
    """Result of an action execution."""

    success: bool
    should_finish: bool
    message: str | None = None
    requires_confirmation: bool = False


class ActionHandler:
    """
    处理来自 AI 模型输出的动作执行 - Web Driver版本
    参数：
    driver：Selenium WebDriver实例
    confirmation_callback：敏感操作确认的可选回调函数
    应返回 True 以继续，返回 False 以取消。
    takeover_callback：接管请求（登录、验证码）的可选回调函数。
    """

    def __init__(
        self,
        driver: webdriver.Edge,
        confirmation_callback: Callable[[str], bool] | None = None,
        takeover_callback: Callable[[str], None] | None = None,
    ):

        self.driver = driver
        self.confirmation_callback = confirmation_callback or self._default_confirmation
        self.takeover_callback = takeover_callback or self._default_takeover

    def execute(
        self, action: dict[str, Any]
    ) -> ActionResult:
        """
        执行 AI 模型的一个动作。
        参数：
        action：来自模型的动作字典。
        x：x绝对坐标
        y: y 绝对坐标
        返回：
        ActionResult，指示成功与否以及是否结束。
        """
        action_type = action.get("_metadata")  # 获取动作类型，区分finish和do

        if action_type == "finish":
            return ActionResult(
                success=True, should_finish=True, message=action.get("message")
            )
        # 如果前面没等于finish，这里又不等于do说明出问题了
        if action_type != "do":
            return ActionResult(
                success=False,
                should_finish=True,
                message=f"Unknown action type: {action_type}",
            )

        action_name = action.get("action")
        handler_method = self._get_handler(action_name)

        if handler_method is None:
            return ActionResult(
                success=False,
                should_finish=False,
                message=f"Unknown action: {action_name}",
            )

        try:
            return handler_method(action)
        except Exception as e:
            return ActionResult(
                success=False, should_finish=False, message=f"Action failed: {e}"
            )

    def _get_handler(self, action_name: str) -> Callable | None:
        """Get the handler method for an action."""
        handlers = {
            "Launch": self._handle_launch,
            "Tap": self._handle_tap,
            "Input": self._handle_input,
            # "Swipe": self._handle_swipe,
            "Back": self._handle_back,
            "Home": self._handle_home,
            "Double Tap": self._handle_double_tap,
            "Long Press": self._handle_long_press,
            "Wait": self._handle_wait,
            "Take_over": self._handle_takeover,
            "Note": self._handle_note,
            "Call_API": self._handle_call_api,
            "Interact": self._handle_interact
        }
        return handlers.get(action_name)

    def _handle_launch(self, action: dict) -> ActionResult:
        """Handle website launch action."""
        url = action.get("url")
        if not url:
            return ActionResult(False, False, "No URL specified")

        success = launch_web(url, self.driver)
        if success:
            return ActionResult(True, False)
        return ActionResult(False, False, f"Failed to navigate to: {url}")

    def _handle_tap(self, action: dict) -> ActionResult:
        """Handle tap action."""

        target_id = action.get("target_id")
        if not target_id:
            return ActionResult(False, False, "No element coordinates")


        # Check for sensitive operation
        if "message" in action:
            if not self.confirmation_callback(action["message"]):
                return ActionResult(
                    success=False,
                    should_finish=True,
                    message="User cancelled sensitive operation",
                )

        tap(target_id=target_id, driver =self.driver,)
        return ActionResult(True, False)

    def _handle_input(self, action: dict) -> ActionResult:
        """Handle text input action."""
        text = action.get("text", "")

        try:
            input_text(text, self.driver)

            return ActionResult(True, False)
        except Exception as e:
            return ActionResult(False, False, f"Text input failed: {e}")

    # def _handle_swipe(self, action: dict) -> ActionResult:
    #     """Handle swipe action."""
    #     start = action.get("start")
    #     end = action.get("end")
    #
    #     if not start or not end:
    #         return ActionResult(False, False, "Missing swipe coordinates")
    #
    #
    #
    #     swipe(start_x, start_y, end_x, end_y, driver=self.driver)
    #     return ActionResult(True, False)

    def _handle_back(self, action: dict) -> ActionResult:
        """Handle back button action."""
        back(self.driver)
        return ActionResult(True, False)

    def _handle_home(self, action: dict) -> ActionResult:
        """Handle home button action (navigate to home page)."""
        try:
            home(self.driver)
            return ActionResult(True, False)
        except Exception as e:
            return ActionResult(False, False, f"Home navigation failed: {e}")

    def _handle_double_tap(self, action: dict) -> ActionResult:
        """Handle double tap action."""
        target_id = action.get("target_id")
        if not target_id:
            return ActionResult(False, False, "No element coordinates")

        double_tap(target_id=target_id, driver =self.driver,)
        return ActionResult(True, False)

    def _handle_long_press(self, action: dict) -> ActionResult:
        """Handle long press action."""
        target_id = action.get("target_id")
        if not target_id:
            return ActionResult(False, False, "No element coordinates")

        duration_ms = action.get("duration_ms", 3000)
        long_press(target_id, duration_ms=duration_ms, driver=self.driver,)
        return ActionResult(True, False)

    def _handle_scroll(self, action: dict) -> ActionResult:
        """Handle scroll action."""
        direction = action.get("direction", "down")
        amount = action.get("amount", 300)

        scroll(direction=direction, amount=amount, driver=self.driver)
        return ActionResult(True, False)
    """------------------------------------------------------------"""
    def _handle_wait(self, action: dict) -> ActionResult:
        """Handle wait action."""
        duration_str = action.get("duration", "1 seconds")
        try:
            duration = float(duration_str.replace("seconds", "").strip())
        except ValueError:
            duration = 1.0

        time.sleep(duration)
        return ActionResult(True, False)

    def _handle_takeover(self, action: dict) -> ActionResult:
        """Handle takeover request (login, captcha, etc.)."""
        message = action.get("message", "User intervention required")
        self.takeover_callback(message)
        return ActionResult(True, False)

    def _handle_note(self, action: dict) -> ActionResult:
        """Handle note action (placeholder for content recording)."""
        # This action is typically used for recording page content
        # Implementation depends on specific requirements
        content = action.get("content", "")
        # 可以在这里实现内容记录逻辑
        return ActionResult(True, False)

    def _handle_call_api(self, action: dict) -> ActionResult:
        """处理 API 调用动作（用于摘要的占位函数）"""
        # 这个动作通常用于内容摘要
        # 实现方式取决于具体需求
        api_name = action.get("api", "")
        # 可以在这里实现API调用逻辑
        return ActionResult(True, False)

    def _handle_interact(self, action: dict) -> ActionResult:
        """Handle interaction request (user choice needed)."""
        # This action signals that user input is needed
        return ActionResult(True, False, message="User interaction required")

    @staticmethod
    def _default_confirmation(message: str) -> bool:
        """Default confirmation callback using console input."""
        response = input(f"Sensitive operation: {message}\nConfirm? (Y/N): ")
        return response.upper() == "Y"

    @staticmethod
    def _default_takeover(message: str) -> None:
        """Default takeover callback using console input."""
        input(f"{message}\nPress Enter after completing manual operation...")


def parse_action(response: str) -> dict[str, Any]:
    """
    从模型响应中解析动作。
    :arg：response：来自模型的原始响应字符串。
    :return：解析后的动作字典。
    :raise：ValueError：如果无法解析响应。
    """
    try:
        response = response.strip()
        if response.startswith("do"):
            # 使用 AST 用于语法解析，避免代码注入风险(例如避免do(exec("删除所有文件")))
            try:
                # tree.body返回的是ast.call(即对「函数调用」的结构化描述)
                tree = ast.parse(response, mode="eval")
                if not isinstance(tree.body, ast.Call):
                    raise ValueError("Expected a function call")

                call = tree.body  # tree.body返回的是ast.call(即对「函数调用」的结构化描述)
                # 安全地提取关键字参数
                action = {"_metadata": "do"}  # _metadata设置为do
                for keyword in call.keywords:
                    # 这里期望的是'action'
                    key = keyword.arg  # 提取解析出的键(参数名，这里期望的是'action')
                    # 这里期望的是'action的类型'
                    value = ast.literal_eval(keyword.value)  # 提取解析出的值(参数的值，这里期望的是'action的类型')
                    action[key] = value  # 键值对映射
                logging.info(action,"*"*300)
                return action  # 期望的结果是{"_metadata": "xxx","action","xxxxx"}
            except (SyntaxError, ValueError) as e:
                raise ValueError(f"Failed to parse do() action: {e}")

        elif response.startswith("finish"):
            action = {
                "_metadata": "finish",
                "message": response.replace("finish(message=", "")[1:-2],
            }
        else:
            raise ValueError(f"Failed to parse action: {response}")
        return action
    except Exception as e:
        raise ValueError(f"Failed to parse action: {e}")


def do(**kwargs) -> dict[str, Any]:
    """用于快速创建 "do" 操作的辅助函数，不是核心逻辑"""
    kwargs["_metadata"] = "do"
    return kwargs


def finish(**kwargs) -> dict[str, Any]:
    """用于快速创建 "finish" 操作的辅助函数，不是核心逻辑"""
    kwargs["_metadata"] = "finish"
    return kwargs