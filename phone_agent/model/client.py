"""Model client for AI inference using OpenAI-compatible API."""

import json
import time
from dataclasses import dataclass, field
from typing import Any

from openai import OpenAI

from phone_agent.config.i18n import get_message


@dataclass
class ModelConfig:
    """Configuration for the AI model."""

    base_url: str = "http://localhost:8000/v1"
    api_key: str = "EMPTY"
    model_name: str = "autoglm-phone-9b"
    max_tokens: int = 3000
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

        '----------，以下变量不关键'
        # 缓冲区：用于暂存可能不完整的标记前缀（避免误判行动标记）
        buffer = ""
        # 行动阶段标记：模型输出中表示思考结束、开始行动指令的关键字
        action_markers = ["finish(message=", "do(action="]
        in_action_phase = False  # 状态标记：是否已进入行动指令阶段（避免重复处理）
        first_token_received = False  # 状态标记：是否已收到第一个有效内容片段
        '------------'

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
                '''-----------------------------------------------------------------------'''
                "此处开始的一段代码无关键作用，主要是计算耗时和实时展示解析结果"
                # 记录首token接收时间（仅首次收到内容时记录）
                if not first_token_received:
                    time_to_first_token = time.time() - start_time
                    first_token_received = True

                # 若已进入行动阶段，仅累加内容不做打印处理
                if in_action_phase:
                    continue

                # 将当前片段内容加入缓冲区
                buffer += chunk_content

                # 检查缓冲区中是否包含完整的行动标记
                marker_found = False
                for marker in action_markers: # 上文定义的action_markers = ["finish(message=", "do(action="]
                    if marker in buffer:
                        # 找到行动标记：拆分思考部分和行动部分，
                        "下面三行代码没什么用，只是用来打印"
                        thinking_part, remaining = buffer.split(marker, 1)
                        print(thinking_part, end="", flush=True)
                        print()

                        in_action_phase = True  # 标记进入行动阶段
                        marker_found = True

                        # 记录思考阶段结束时间（仅首次标记时记录）
                        if time_to_thinking_end is None:
                            time_to_thinking_end = time.time() - start_time

                        break  # 找到一个标记即可，跳出循环

                # 若已找到标记，跳过后续缓冲区检查，继续处理下一个片段
                if marker_found:
                    continue

                # 检查缓冲区是否以某个行动标记的前缀结尾（避免误判未完整的标记）
                is_potential_marker = False
                for marker in action_markers:
                    # 遍历标记的所有可能前缀长度（1到标记长度-1）
                    for prefix_len in range(1, len(marker)):
                        if buffer.endswith(marker[:prefix_len]):
                            is_potential_marker = True
                            break
                    if is_potential_marker:
                        break

                # 若缓冲区不包含任何标记前缀，说明内容安全可打印
                if not is_potential_marker:
                    print(buffer, end="", flush=True)  # 实时打印思考内容（不换行）
                    buffer = ""  # 打印后清空缓冲区

        # 计算总推理耗时（从请求开始到接收完所有片段）
        total_time = time.time() - start_time
        '''----------------------------------------------------------------------------------'''
        # 调用内部解析方法，将完整原始响应拆分为思考文本和行动指令
        thinking, action = self._parse_response(raw_content)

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
        print(f"{get_message('total_inference_time', lang)}:          {total_time:.3f}s")
        print("=" * 50)  # 分隔线

        # 构造并返回ModelResponse对象，包含所有关键信息
        return ModelResponse(
            thinking=thinking,  # 解析后的思考文本
            action=action,  # 解析后的行动指令
            raw_content=raw_content,  # 完整原始响应内容
            time_to_first_token=time_to_first_token,  # 首token耗时
            time_to_thinking_end=time_to_thinking_end,  # 思考阶段结束耗时
            total_time=total_time,  # 总推理耗时
        )
    def _parse_response(self, content: str) -> tuple[str, str]:
        """
        将模型响应解析为思考部分和行动部分
        解析规则：
        1. 如果内容包含 “finish (message=”，则该内容之前的所有部分为思考部分，从 “finish (message=” 开始的所有部分为行动部分。
        2. 如果规则 1 不适用，但内容包含 “do (action=”，则该内容之前的所有部分为思考部分，从 “do (action=” 开始的所有部分为行动部分。
        3. 备用方案：如果内容包含 “”，则使用带有 XML 标签的旧版解析方式。
        4. 否则，返回空的思考部分，并将全部内容作为行动部分。

        参数：
        content：原始响应内容。
        返回：
        （思考部分，行动部分）的元组。
        """
        # Rule 1: Check for finish(message=
        if "finish(message=" in content:
            parts = content.split("finish(message=", 1)
            thinking = parts[0].strip()
            action = "finish(message=" + parts[1]
            return thinking, action

        # Rule 2: Check for do(action=
        if "do(action=" in content:
            parts = content.split("do(action=", 1)
            thinking = parts[0].strip()
            action = "do(action=" + parts[1]
            return thinking, action

        # Rule 3: Fallback to legacy XML tag parsing
        if "<answer>" in content:
            parts = content.split("<answer>", 1)
            thinking = parts[0].replace("<think>", "").replace("</think>", "").strip()
            action = parts[1].replace("</answer>", "").strip()
            return thinking, action

        # Rule 4: No markers found, return content as action
        return "", content


class MessageBuilder:
    """用于构建对话消息的辅助类"""

    @staticmethod
    def create_system_message(content: str) -> dict[str, Any]:
        """Create a system message."""
        return {"role": "system", "content": content}

    @staticmethod
    def create_user_message(
        text: str, image_base64: str | None = None
    ) -> dict[str, Any]:
        """
        Create a user message with optional image.

        Args:
            text: Text content.
            image_base64: Optional base64-encoded image.

        Returns:
            Message dictionary.
        """
        content = []

        if image_base64:
            content.append(
                {
                    "type": "image_url",
                    "image_url": {"url": f"data:image/png;base64,{image_base64}"},
                }
            )

        content.append({"type": "text", "text": text})

        return {"role": "user", "content": content}

    @staticmethod
    def create_assistant_message(content: str) -> dict[str, Any]:
        """Create an assistant message."""
        return {"role": "assistant", "content": content}

    @staticmethod
    def remove_images_from_message(message: dict[str, Any]) -> dict[str, Any]:
        """
        Remove image content from a message to save context space.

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
    def build_screen_info(current_app: str, **extra_info) -> str:
        """
        Build screen info string for the model.

        Args:
            current_app: Current app name.
            **extra_info: Additional info to include.

        Returns:
            JSON string with screen info.
        """
        info = {"current_app": current_app, **extra_info}
        return json.dumps(info, ensure_ascii=False)
