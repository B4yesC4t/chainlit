"""LLM 客户端封装，统一管理 API 调用"""
import json
import os
from typing import Any, AsyncGenerator

from openai import AsyncOpenAI
from pydantic import BaseModel


class LLMClient:
    """统一的 LLM 客户端封装"""

    def __init__(
        self,
        api_key: str | None = None,
        base_url: str = "https://openrouter.ai/api/v1",
        default_model: str | None = None,
    ):
        self.client = AsyncOpenAI(
            api_key=api_key or os.getenv("OPENROUTER_API_KEY"),
            base_url=base_url,
        )
        self.default_model = default_model or os.getenv(
            "DEFAULT_MODEL", "anthropic/claude-3.5-sonnet"
        )
        self._extra_headers = {
            "HTTP-Referer": "http://localhost:8000",
            "X-Title": "Chainlit Chat App",
        }

    async def chat(
        self,
        messages: list[dict[str, Any]],
        model: str | None = None,
        temperature: float = 0.7,
        max_tokens: int | None = None,
        **kwargs,
    ) -> str:
        """普通聊天请求"""
        response = await self.client.chat.completions.create(
            model=model or self.default_model,
            messages=messages,
            temperature=temperature,
            max_tokens=max_tokens,
            extra_headers=self._extra_headers,
            **kwargs,
        )
        return response.choices[0].message.content or ""

    async def chat_stream(
        self,
        messages: list[dict[str, Any]],
        model: str | None = None,
        temperature: float = 0.7,
        **kwargs,
    ) -> AsyncGenerator[str, None]:
        """流式聊天请求"""
        stream = await self.client.chat.completions.create(
            model=model or self.default_model,
            messages=messages,
            temperature=temperature,
            stream=True,
            extra_headers=self._extra_headers,
            **kwargs,
        )
        async for chunk in stream:
            if chunk.choices[0].delta.content:
                yield chunk.choices[0].delta.content

    async def structured_output(
        self,
        messages: list[dict[str, Any]],
        response_model: type[BaseModel],
        model: str | None = None,
        temperature: float = 0.3,
        **kwargs,
    ) -> BaseModel:
        """
        获取结构化输出（使用 JSON Schema 提示词引导）

        Args:
            messages: 消息列表
            response_model: Pydantic 模型类
            model: 模型名称
            temperature: 温度（结构化输出建议较低）

        Returns:
            解析后的 Pydantic 模型实例
        """
        # 获取 JSON Schema
        schema = response_model.model_json_schema()
        json_instruction = (
            "\n\n请严格按照以下 JSON 格式输出，不要添加任何额外文字：\n"
            f"```json\n{json.dumps(schema, indent=2, ensure_ascii=False)}\n```"
        )

        # 修改消息，添加 JSON 格式要求
        modified_messages = messages.copy()
        if modified_messages and modified_messages[0].get("role") == "system":
            modified_messages[0] = {
                "role": "system",
                "content": modified_messages[0]["content"] + json_instruction,
            }
        else:
            modified_messages.insert(
                0, {"role": "system", "content": json_instruction}
            )

        response = await self.chat(
            messages=modified_messages,
            model=model,
            temperature=temperature,
            **kwargs,
        )

        # 解析 JSON 响应
        json_str = response
        if "```json" in response:
            json_str = response.split("```json")[1].split("```")[0]
        elif "```" in response:
            json_str = response.split("```")[1].split("```")[0]

        data = json.loads(json_str.strip())
        return response_model.model_validate(data)
