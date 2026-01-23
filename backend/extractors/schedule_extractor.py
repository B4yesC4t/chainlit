"""日程和联系人提取器"""
import json
from typing import Any

from core.llm_client import LLMClient
from models.extraction import ExtractionResult
from .prompts import SCHEDULE_EXTRACTION_PROMPT


class ScheduleExtractor:
    """日程和联系人提取器"""

    def __init__(self, llm_client: LLMClient):
        self.llm_client = llm_client

    async def extract(
        self,
        content: str | list[dict[str, Any]],
        context: list[dict[str, Any]] | None = None,
    ) -> ExtractionResult:
        """
        从用户输入中提取日程和联系人信息

        Args:
            content: 用户输入（文本或包含图片的多模态内容）
            context: 可选的上下文历史

        Returns:
            ExtractionResult: 提取结果
        """
        messages = self._build_messages(content, context)

        try:
            # 调用 LLM 获取响应
            response = await self.llm_client.chat(
                messages=messages,
                temperature=0.3,  # 使用较低温度以获得更稳定的结构化输出
            )

            # 解析 JSON 响应
            result = self._parse_response(response)
            result.raw_response = response
            return result

        except json.JSONDecodeError as e:
            return ExtractionResult(
                success=False,
                error_message=f"JSON 解析失败: {e}",
                raw_response=str(e),
            )
        except Exception as e:
            return ExtractionResult(
                success=False,
                error_message=f"提取失败: {e}",
                raw_response=str(e),
            )

    def _build_messages(
        self,
        content: str | list[dict[str, Any]],
        context: list[dict[str, Any]] | None = None,
    ) -> list[dict[str, Any]]:
        """构建消息列表"""
        messages = [{"role": "system", "content": SCHEDULE_EXTRACTION_PROMPT}]

        if context:
            # 只添加非 system 消息
            for msg in context:
                if msg.get("role") != "system":
                    messages.append(msg)

        messages.append({"role": "user", "content": content})
        return messages

    def _parse_response(self, response: str) -> ExtractionResult:
        """解析 LLM 响应为 ExtractionResult"""
        # 提取 JSON 部分
        json_str = response
        if "```json" in response:
            json_str = response.split("```json")[1].split("```")[0]
        elif "```" in response:
            json_str = response.split("```")[1].split("```")[0]

        data = json.loads(json_str.strip())
        return ExtractionResult.model_validate(data)

    async def extract_with_image(
        self,
        text: str | None,
        image_data: str,
        mime_type: str = "image/png",
    ) -> ExtractionResult:
        """
        从图片中提取日程和联系人信息

        Args:
            text: 可选的文字说明
            image_data: base64 编码的图片数据
            mime_type: 图片 MIME 类型

        Returns:
            ExtractionResult: 提取结果
        """
        content: list[dict[str, Any]] = []
        if text:
            content.append({"type": "text", "text": text})

        content.append(
            {
                "type": "image_url",
                "image_url": {"url": f"data:{mime_type};base64,{image_data}"},
            }
        )

        return await self.extract(content)
