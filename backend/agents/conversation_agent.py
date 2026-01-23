"""多轮对话 Agent"""
from typing import Any, AsyncGenerator

from core.llm_client import LLMClient
from models.extraction import ConversationState
from extractors.prompts import CONVERSATION_AGENT_PROMPT


class ConversationAgent:
    """复杂多轮对话 Agent"""

    def __init__(self, llm_client: LLMClient):
        self.llm_client = llm_client

    def _build_system_prompt(self, state: ConversationState) -> str:
        """根据对话状态构建系统提示词"""
        context_parts = []

        context_parts.append(f"- 当前对话轮次: {state.turn_count}")

        if state.confirmed_schedules:
            context_parts.append(f"- 已确认日程: {len(state.confirmed_schedules)} 个")
            for s in state.confirmed_schedules:
                context_parts.append(f"  - {s.title}")

        if state.confirmed_contacts:
            context_parts.append(f"- 已确认联系人: {len(state.confirmed_contacts)} 个")
            for c in state.confirmed_contacts:
                context_parts.append(f"  - {c.name}")

        if state.pending_schedules:
            context_parts.append(f"- 待确认日程: {len(state.pending_schedules)} 个")

        if state.pending_contacts:
            context_parts.append(f"- 待确认联系人: {len(state.pending_contacts)} 个")

        if state.context_summary:
            context_parts.append(f"- 上下文摘要: {state.context_summary}")

        context_info = "\n".join(context_parts) if context_parts else "无特殊上下文"
        return CONVERSATION_AGENT_PROMPT.format(context_info=context_info)

    async def process(
        self,
        content: str | list[dict[str, Any]],
        history: list[dict[str, Any]],
        state: ConversationState,
    ) -> AsyncGenerator[str, None]:
        """
        处理用户消息并生成流式响应

        Args:
            content: 用户输入
            history: 对话历史
            state: 当前对话状态

        Yields:
            str: 响应文本片段
        """
        # 构建消息
        messages = [{"role": "system", "content": self._build_system_prompt(state)}]

        # 添加历史消息（跳过原有的 system message）
        for msg in history:
            if msg.get("role") != "system":
                messages.append(msg)

        # 添加当前用户消息
        messages.append({"role": "user", "content": content})

        # 流式生成响应
        async for token in self.llm_client.chat_stream(messages):
            yield token

    async def generate_confirmation_response(
        self,
        state: ConversationState,
        user_confirmed: bool,
        user_message: str | None = None,
    ) -> AsyncGenerator[str, None]:
        """
        生成确认后的响应

        Args:
            state: 对话状态
            user_confirmed: 用户是否确认
            user_message: 用户的确认消息

        Yields:
            str: 响应文本片段
        """
        if user_confirmed:
            # 用户确认了，生成确认响应
            prompt = self._build_confirmation_prompt(state)
        else:
            # 用户取消或修改，询问需要修改什么
            prompt = "用户没有确认提取的信息。请询问用户需要修改哪些内容，或者是否有其他需求。"

        messages = [
            {"role": "system", "content": self._build_system_prompt(state)},
            {"role": "user", "content": prompt},
        ]

        if user_message:
            messages.append({"role": "user", "content": f"用户说：{user_message}"})

        async for token in self.llm_client.chat_stream(messages):
            yield token

    def _build_confirmation_prompt(self, state: ConversationState) -> str:
        """构建确认后的提示"""
        parts = ["用户已确认以下信息：\n"]

        if state.pending_schedules:
            parts.append("日程：")
            for s in state.pending_schedules:
                parts.append(f"- {s.title}")
                if s.start_time:
                    parts.append(f"  时间：{s.start_time}")
                if s.location:
                    parts.append(f"  地点：{s.location}")

        if state.pending_contacts:
            parts.append("\n联系人：")
            for c in state.pending_contacts:
                parts.append(f"- {c.name}")
                if c.phone:
                    parts.append(f"  电话：{c.phone}")
                if c.email:
                    parts.append(f"  邮箱：{c.email}")

        parts.append("\n请确认这些信息已被记录，并询问用户是否还有其他需求。")
        return "\n".join(parts)
