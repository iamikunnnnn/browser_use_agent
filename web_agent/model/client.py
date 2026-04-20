"""Model client for AI inference using OpenAI-compatible API."""

import json
import time
from dataclasses import dataclass, field
from typing import Any

from openai import OpenAI
from selenium.webdriver.common.by import By

from web_agent.config.i18n import get_message


@dataclass
class ModelConfig:
    """Configuration for the AI model."""

    base_url: str = "https://api.siliconflow.cn/v1"
    api_key: str = "sk-xtgeyahfmjxvrxjygvnwfywbezskstroipqofybruqldkgor"
    model_name: str = "Qwen/Qwen3-VL-8B-Instruct"
    max_tokens: int = 8000
    temperature: float = 0.0
    top_p: float = 0.85
    frequency_penalty: float = 0.2
    extra_body: dict[str, Any] = field(default_factory=dict)
    lang: str = "cn"  # Language for UI messages: 'cn' or 'en'


@dataclass
class ModelResponse:
    """Response from the AI model."""

    thinking: str
    action: str
    raw_content: str
    # Performance metrics
    time_to_first_token: float | None = None  # Time to first token (seconds)
    time_to_thinking_end: float | None = None  # Time to thinking end (seconds)
    total_time: float | None = None  # Total inference time (seconds)


class ModelClient:
    """
    Client for interacting with OpenAI-compatible vision-language models.

    Args:
        config: Model configuration.
    """

    def __init__(self, config: ModelConfig | None = None):
        self.config = config or ModelConfig()
        self.client = OpenAI(base_url=self.config.base_url, api_key=self.config.api_key)

    from typing import Any, List, Dict
    import time

    def request(self, messages: list[dict[str, Any]]) -> ModelResponse:
        """
        向大模型发送对话请求，流式接收响应并解析为思考过程和行动指令。
        核心逻辑：
        1. 流式请求模型，实时接收响应片段
        2. 追踪首token时间、思考阶段结束时间等性能指标
        3. 实时打印思考过程（行动标记前的内容），屏蔽行动指令的实时输出
        4. 解析完整响应为思考文本和行动指令，返回包含性能指标的结果对象
        Args:
            messages: 采用OpenAI格式的消息字典列表，结构通常为[{"role": "user/assistant", "content": "..."}]

        Returns:
            ModelResponse: 包含思考文本、行动指令、原始响应内容及各项性能指标的响应对象

        Raises:
            ValueError: 当响应内容无法被正确解析为思考和行动两部分时触发
        """
        # 记录请求开始时间（用于计算各项耗时指标）
        start_time = time.time()
        # 首token接收时间（从请求开始到收到第一个有效内容片段的耗时）
        time_to_first_token = None
        # 思考阶段结束时间（从请求开始到检测到行动标记的耗时）
        time_to_thinking_end = None

        # 调用模型客户端发送流式请求
        # 配置参数均从实例的config属性读取，保证配置一致性
        stream = self.client.chat.completions.create(
            messages=messages,  # 对话历史消息列表
            model=self.config.model_name,  # 模型名称（如gpt-3.5-turbo）
            max_tokens=self.config.max_tokens,  # 生成响应的最大token数限制
            temperature=self.config.temperature,  # 随机性参数（0-2，值越高越随机）
            top_p=self.config.top_p,  # 核采样参数（0-1，控制生成内容的多样性）
            frequency_penalty=self.config.frequency_penalty,  # 重复token惩罚
            extra_body=self.config.extra_body,  # 额外的请求体参数（如自定义扩展字段）
            stream=True,  # 启用流式响应（实时接收片段，而非等待完整响应）
        )

        raw_content = ""  # 存储完整的原始响应内容



        # 迭代处理流式响应的每个片段（chunk）
        for chunk in stream:
            # 跳过无有效选择项的空片段
            if len(chunk.choices) == 0:
                continue

            # 获取当前片段的内容（delta表示增量内容，流式响应的核心）
            chunk_content = chunk.choices[0].delta.content
            if chunk_content is not None:
                # 累加完整原始响应
                raw_content += chunk_content

        # 调用内部解析方法，将完整原始响应拆分为思考文本和行动指令
        thinking, action = self._parse_response(raw_content)
        print('--------------thingking--')
        print(thinking)
        print('--------------thingking--')
        # 打印性能指标汇总（按配置的语言输出）
        lang = self.config.lang
        print()  # 空行分隔思考内容和性能指标
        print("=" * 50)  # 分隔线
        print(f"⏱️  {get_message('performance_metrics', lang)}:")  # 性能指标标题（多语言支持）
        print("-" * 50)  # 分隔线
        # 打印首token耗时（若有数据）
        if time_to_first_token is not None:
            print(f"{get_message('time_to_first_token', lang)}: {time_to_first_token:.3f}s")
        # 打印思考阶段结束耗时（若有数据）
        if time_to_thinking_end is not None:
            print(f"{get_message('time_to_thinking_end', lang)}:        {time_to_thinking_end:.3f}s")
        # 打印总推理耗时

        print("=" * 50)  # 分隔线

        # 构造并返回ModelResponse对象，包含所有关键信息
        return ModelResponse(
            thinking=thinking,  # 解析后的思考文本
            action=action,  # 解析后的行动指令
            raw_content=raw_content,  # 完整原始响应内容
            time_to_first_token=time_to_first_token,  # 首token耗时
            time_to_thinking_end=time_to_thinking_end,  # 思考阶段结束耗时

        )

    def _parse_response(self, content: str) -> tuple[str, str]:
        # Rule 1: Check for XML tags first (legacy format)
        if "<answer>" in content:
            parts = content.split("<answer>", 1)
            thinking = parts[0].replace("<consider>", "").replace("</consider>", "").strip()
            action = parts[1].replace("</answer>", "").strip()
            return thinking, action

        # Rule 2: Check for finish(message=
        if "finish(message=" in content:
            parts = content.split("finish(message=", 1)
            thinking = parts[0].strip()
            action = "finish(message=" + parts[1]
            return thinking, action

        # Rule 3: Check for do(action=
        if "do(action=" in content:
            parts = content.split("do(action=", 1)
            thinking = parts[0].strip()
            action = "do(action=" + parts[1]
            return thinking, action

        # Rule 4: No markers found
        return "", content


class MessageBuilder:
    """用于构建对话消息的辅助类"""

    @staticmethod
    def create_system_message(content: str) -> dict[str, Any]:
        """Create a system message."""
        return {"role": "system", "content": content}
    from typing import Any

    @staticmethod
    def create_user_message(
            text: str, DOM: str | None = None, image_base64: str | None = None
    ) -> dict[str, Any]:
        """
        Create a user message with optional image (符合OpenAI接口规范).

        Args:
            text: Text content.
            DOM: Optional DOM content (转为文本嵌入到text中).
            image_base64: Optional base64-encoded image.

        Returns:
            Message dictionary (仅包含text/image_url类型).
        """
        content = []

        # 1. 处理DOM：转为文本格式嵌入（模型无法识别DOM类型，必须转文本）
        combined_text = text
        if DOM:
            combined_text = f"【DOM内容】(((：{DOM}\n【用户提问】：{text})))【DOM内容】"

        # 2. 添加文本内容
        content.append({"type": "text", "text": combined_text})

        # 3. 处理图片（保持原有逻辑，image_url是支持的类型）
        if image_base64:
            content.append(
                {
                    "type": "image_url",
                    "image_url": {"url": f"data:image/png;base64,{image_base64}"},
                }
            )

        return {"role": "user", "content": content}

    @staticmethod
    def create_assistant_message(content: str) -> dict[str, Any]:
        """Create an assistant message."""
        return {"role": "assistant", "content": content}

    @staticmethod
    def remove_from_message(message: dict[str, Any]) -> dict[str, Any]:
        """
        Remove image content from a message to save context space.
        通过把content直接设为text的方式进行
        Args:
            message: Message dictionary.

        Returns:
            Message with images removed.
        """
        if isinstance(message.get("content"), list):
            message["content"] = [
                item for item in message["content"] if item.get("type") == "text"
            ]
        return message

    @staticmethod
    def squeeze_DOM(driver):
        script = """
        function getAccessibilityTree() {
            const interactiveElements = document.querySelectorAll(
                'a, button, input, select, textarea, [role="button"], [onclick],[aria-pressed],[aria-expanded],[onclick],[data-show-ext],[data-observered],[data-click],[data-action],[style*="cursor: pointer"]'
            );

            const tree = [];
            let visibleIndex = 0;  // 使用独立计数器

            interactiveElements.forEach((el) => {
                const rect = el.getBoundingClientRect();
                // 只保留可见元素
                if (rect.width === 0 || rect.height === 0) return;

                tree.push({
                    id: visibleIndex,  // 使用从0开始的连续索引
                    tag: el.tagName.toLowerCase(),
                    text: (el.innerText || el.value || el.placeholder || '').slice(0, 50),
                    attrs: {
                        href: el.href || '',
                        type: el.type || '',
                        name: el.name || '',
                        placeholder: el.placeholder || null,
                        "aria-label": el.getAttribute("aria-label") || ""
                    },
                    pos: [Math.round(rect.x), Math.round(rect.y)]
                });

                visibleIndex++;  // 递增
            });
            return tree;
        }
        return getAccessibilityTree();
        """

        elements = driver.execute_script(script)

        # 转换为紧凑文本格式
        lines = []
        for el in elements:
            attrs = ' '.join(f'{k}={v}' for k, v in el['attrs'].items() if v)
            text = el['text'].strip()[:100]
            lines.append(f"[{el['id']}] {el['tag']} \"{text}\" {attrs}")

        return '\n'.join(lines)
    @staticmethod
    def remove_target(driver):
        """
        删除target避免打开新的标签页
        :return:
        """
        driver.execute_script("""
        var links = document.querySelectorAll('a[target="_blank"]');
        links.forEach(a => a.removeAttribute('target'));
        """)
        return driver

    @staticmethod
    def remover_history_DOM(message:dict[str,Any]) -> dict[str,Any]:
        """
        :param content:
        :return:
        """
        import re

        try:
            pattern = r"【DOM内容】\(\(\(.*?\)\)\)【DOM内容】"

            # 删除匹配的内容
            message["content"][0]["text"] = re.sub(pattern, "", message["content"][0]["text"], flags=re.DOTALL)
            return message
        except:
            return message

