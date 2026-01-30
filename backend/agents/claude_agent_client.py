"""Claude Agent SDK client wrapper for multi-turn conversations"""

import logging
import os
from dataclasses import dataclass, field
from typing import Any, AsyncGenerator

from claude_agent_sdk import (
    ClaudeAgentOptions,
    query,
    AssistantMessage,
    ResultMessage,
    SystemMessage,
    UserMessage,
    TextBlock,
    ThinkingBlock,
    ToolUseBlock,
    ToolResultBlock,
)

from models.extraction import ConversationState

# Configure logger
logger = logging.getLogger(__name__)
logger.setLevel(logging.DEBUG)


@dataclass
class ClaudeSessionState:
    """Tracks Claude Agent SDK session state"""

    session_id: str | None = None
    initialized: bool = False
    context_passed: bool = False


@dataclass
class AgentMessage:
    """Structured message from Claude Agent for rich frontend display"""

    type: str  # "text", "thinking", "tool_use", "tool_result"
    content: str
    metadata: dict | None = None

    def to_dict(self) -> dict:
        return {
            "type": self.type,
            "content": self.content,
            "metadata": self.metadata or {},
        }


class ClaudeAgentClient:
    """Wrapper for Claude Agent SDK with Chainlit integration"""

    def __init__(
        self,
        system_prompt: str,
        allowed_tools: list[str] | None = None,
        permission_mode: str = "acceptEdits",
    ):
        self.system_prompt = system_prompt
        self.allowed_tools = allowed_tools or ["WebSearch"]
        self.permission_mode = permission_mode

    async def process(
        self,
        content: str | list[dict[str, Any]],
        history: list[dict[str, Any]],
        state: ConversationState,
        claude_session: ClaudeSessionState,
    ) -> AsyncGenerator[AgentMessage, None]:
        """
        Process a message using Claude Agent SDK with session resumption.

        Args:
            content: User message content (text or multimodal)
            history: Conversation history
            state: Current conversation state
            claude_session: Claude session state for resumption

        Yields:
            AgentMessage objects for rich frontend display
        """
        logger.debug("=" * 50)
        logger.debug("[ClaudeAgent] Starting process()")
        logger.debug(f"[ClaudeAgent] Session state: initialized={claude_session.initialized}, session_id={claude_session.session_id}")
        logger.debug(f"[ClaudeAgent] Conversation state: turn={state.turn_count}, pending_schedules={len(state.pending_schedules)}, pending_contacts={len(state.pending_contacts)}")

        # Build context prompt from conversation state
        context_prompt = self._build_context_prompt(state, history, claude_session)
        logger.debug(f"[ClaudeAgent] Context prompt length: {len(context_prompt)} chars")

        # Prepare the user message
        user_message = self._format_user_content(content)
        logger.debug(f"[ClaudeAgent] User message: {user_message[:200]}..." if len(user_message) > 200 else f"[ClaudeAgent] User message: {user_message}")

        # Full prompt includes context (if first time) plus user message
        if context_prompt:
            full_prompt = f"{context_prompt}\n\n用户消息: {user_message}"
        else:
            full_prompt = user_message

        logger.debug(f"[ClaudeAgent] Full prompt length: {len(full_prompt)} chars")

        # Configure options with session resumption
        options = ClaudeAgentOptions(
            system_prompt=self.system_prompt,
            allowed_tools=self.allowed_tools,
            permission_mode=self.permission_mode,
            resume=claude_session.session_id if claude_session.initialized else None,
            setting_sources=["user", "project"]        
            )

        logger.debug(f"[ClaudeAgent] Options: allowed_tools={self.allowed_tools}, permission_mode={self.permission_mode}")
        logger.debug(f"[ClaudeAgent] Resume session: {claude_session.session_id if claude_session.initialized else 'None (new session)'}")
        logger.debug("[ClaudeAgent] Calling Claude Agent SDK query()...")

        # Stream response from Claude Agent SDK
        message_count = 0
        async for message in query(prompt=full_prompt, options=options):
            message_count += 1
            # Log message class for debugging
            logger.debug(f"[ClaudeAgent] Message #{message_count}: class={type(message).__name__}")

            # Handle SystemMessage (includes init)
            if isinstance(message, SystemMessage):
                logger.debug(f"[ClaudeAgent] SystemMessage: subtype={message.subtype}, data={message.data}")
                if message.subtype == "init":
                    # Extract session_id from data
                    if isinstance(message.data, dict):
                        claude_session.session_id = message.data.get("session_id")
                    claude_session.initialized = True
                    logger.debug(f"[ClaudeAgent] Session initialized: {claude_session.session_id}")
                continue

            # Handle AssistantMessage
            if isinstance(message, AssistantMessage):
                logger.debug(f"[ClaudeAgent] AssistantMessage: model={message.model}, content_blocks={len(message.content)}")
                for block in message.content:
                    if isinstance(block, TextBlock):
                        text = block.text
                        logger.debug(f"[ClaudeAgent] Yielding TextBlock: {text[:100]}..." if len(text) > 100 else f"[ClaudeAgent] Yielding TextBlock: {text}")
                        yield AgentMessage(type="text", content=text)

                    elif isinstance(block, ThinkingBlock):
                        thinking = block.thinking
                        logger.debug(f"[ClaudeAgent] Yielding ThinkingBlock: {thinking[:100]}..." if len(thinking) > 100 else f"[ClaudeAgent] Yielding ThinkingBlock: {thinking}")
                        yield AgentMessage(
                            type="thinking",
                            content=thinking,
                            metadata={"signature": getattr(block, "signature", None)},
                        )

                    elif isinstance(block, ToolUseBlock):
                        logger.debug(f"[ClaudeAgent] Yielding ToolUseBlock: name={block.name}, id={block.id}")
                        yield AgentMessage(
                            type="tool_use",
                            content=block.name,
                            metadata={
                                "tool_id": block.id,
                                "tool_name": block.name,
                                "tool_input": block.input,
                            },
                        )

                    elif isinstance(block, ToolResultBlock):
                        logger.debug(f"[ClaudeAgent] ToolResultBlock: tool_use_id={block.tool_use_id}")
                        # Tool results are handled via UserMessage, skip here

                    else:
                        logger.debug(f"[ClaudeAgent] Unknown content block: {type(block).__name__}")
                continue

            # Handle ResultMessage (metadata only, don't yield - content already in AssistantMessage)
            if isinstance(message, ResultMessage):
                logger.debug(f"[ClaudeAgent] ResultMessage: subtype={message.subtype}, is_error={message.is_error}, duration_ms={message.duration_ms}")
                logger.debug(f"[ClaudeAgent] ResultMessage cost: ${message.total_cost_usd}, turns={message.num_turns}")
                # Don't yield message.result - it duplicates AssistantMessage content
                continue

            # Handle UserMessage (internal tool results from SDK, not actual user input)
            if isinstance(message, UserMessage):
                parent_id = getattr(message, "parent_tool_use_id", None)
                msg_content = message.content
                logger.debug(f"[ClaudeAgent] UserMessage (tool result): parent_tool_use_id={parent_id}")

                # Extract tool result content
                if isinstance(msg_content, str):
                    result_text = msg_content
                elif isinstance(msg_content, list):
                    # Extract text from content blocks
                    result_parts = []
                    for item in msg_content:
                        if isinstance(item, dict) and item.get("type") == "tool_result":
                            tool_content = item.get("content", "")
                            if isinstance(tool_content, str):
                                result_parts.append(tool_content)
                            elif isinstance(tool_content, list):
                                for c in tool_content:
                                    if isinstance(c, dict) and c.get("type") == "text":
                                        result_parts.append(c.get("text", ""))
                    result_text = "\n".join(result_parts) if result_parts else str(msg_content)
                else:
                    result_text = str(msg_content)

                if result_text:
                    yield AgentMessage(
                        type="tool_result",
                        content=result_text[:500] + "..." if len(result_text) > 500 else result_text,
                        metadata={"parent_tool_use_id": parent_id},
                    )
                continue

            # Unknown message type
            logger.debug(f"[ClaudeAgent] Unknown message type: {type(message).__name__}, attrs={[a for a in dir(message) if not a.startswith('_')]}")

        logger.debug(f"[ClaudeAgent] Query completed. Total messages: {message_count}")
        logger.debug("=" * 50)
        claude_session.context_passed = True

    async def generate_confirmation_response(
        self,
        state: ConversationState,
        user_confirmed: bool,
        user_message: str | None,
        history: list[dict[str, Any]],
        claude_session: ClaudeSessionState,
    ) -> AsyncGenerator[AgentMessage, None]:
        """
        Generate response after user confirmation action.

        Args:
            state: Conversation state
            user_confirmed: Whether user confirmed
            user_message: User's message
            history: Conversation history
            claude_session: Claude session state

        Yields:
            AgentMessage objects for rich frontend display
        """
        logger.debug(f"[ClaudeAgent] generate_confirmation_response: user_confirmed={user_confirmed}")

        if user_confirmed:
            prompt = self._build_confirmation_prompt(state)
        else:
            prompt = "用户没有确认提取的信息。请询问用户需要修改哪些内容，或者是否有其他需求。"

        if user_message:
            prompt = f"{prompt}\n\n用户说：{user_message}"

        logger.debug(f"[ClaudeAgent] Confirmation prompt: {prompt[:200]}...")

        async for token in self.process(prompt, history, state, claude_session):
            yield token

    def _build_context_prompt(
        self,
        state: ConversationState,
        history: list[dict[str, Any]],
        claude_session: ClaudeSessionState,
    ) -> str:
        """Build context prompt for first interaction or context refresh"""
        if claude_session.context_passed:
            # Context already passed in previous turns
            return ""

        parts = ["## 当前对话上下文"]

        # Add state information
        parts.append(f"- 对话轮次: {state.turn_count}")

        if state.confirmed_schedules:
            parts.append(f"- 已确认日程: {len(state.confirmed_schedules)} 个")
            for s in state.confirmed_schedules:
                parts.append(f"  - {s.title}")

        if state.confirmed_contacts:
            parts.append(f"- 已确认联系人: {len(state.confirmed_contacts)} 个")
            for c in state.confirmed_contacts:
                parts.append(f"  - {c.name}")

        if state.pending_schedules:
            parts.append(f"- 待确认日程: {len(state.pending_schedules)} 个")
            for s in state.pending_schedules:
                parts.append(f"  - {s.title}")

        if state.pending_contacts:
            parts.append(f"- 待确认联系人: {len(state.pending_contacts)} 个")
            for c in state.pending_contacts:
                parts.append(f"  - {c.name}")

        if state.context_summary:
            parts.append(f"- 摘要: {state.context_summary}")

        # Add recent conversation history (last N turns for context)
        if history:
            parts.append("\n## 最近对话历史")
            for msg in history[-6:]:  # Last 3 user-assistant pairs
                role = msg.get("role", "")
                content = msg.get("content", "")
                if isinstance(content, list):
                    content = " ".join(
                        c.get("text", "") for c in content if c.get("type") == "text"
                    )
                if role != "system" and content:
                    role_label = "用户" if role == "user" else "助手"
                    # Truncate long content
                    display_content = (
                        content[:200] + "..." if len(content) > 200 else content
                    )
                    parts.append(f"{role_label}: {display_content}")

        return "\n".join(parts)

    def _format_user_content(self, content: str | list[dict[str, Any]]) -> str:
        """Format user content for Claude Agent SDK"""
        if isinstance(content, str):
            return content

        # Extract text from multimodal content
        text_parts = []
        for item in content:
            if item.get("type") == "text":
                text_parts.append(item.get("text", ""))
            elif item.get("type") == "image_url":
                text_parts.append("[图片已附加]")

        return " ".join(text_parts)

    def _build_confirmation_prompt(self, state: ConversationState) -> str:
        """Build prompt for confirmation response"""
        parts = ["用户已确认以下信息：\n"]

        if state.pending_schedules:
            parts.append("添加日程：")
            for s in state.pending_schedules:
                parts.append(f"- {s.title}")
                if s.start_time:
                    parts.append(f"  时间：{s.start_time}")
                if s.location:
                    parts.append(f"  地点：{s.location}")
            
            parts.append("\n 1. 如果日程有明确讨论主题、公司等信息，在互联网上搜索相关信息，为用户准备日程沟通材料和思路。")
            parts.append("\n 2. 结合用户已有的联系人、日程信息信息，给出对用户有用的建议。不要帮用户安排行程、地址等，要和联系人、日程、业务、公司等相关。")

        if state.pending_contacts:
            parts.append("\n添加联系人信息：")
            for c in state.pending_contacts:
                parts.append(f"- {c.name}")
                if c.phone:
                    parts.append(f"  电话：{c.phone}")
                if c.email:
                    parts.append(f"  邮箱：{c.email}")
                
            parts.append("\n 1. 使用 skill： person-profile-analyzer 分析联系人信息，并生成分析报告。")
            parts.append("\n 2. 根据查询到的联系人信息，以及用户已有的联系人、日程信息信息，给出对用户有用的建议。")
        
        parts.append("\n 确保结合用户已有记录，给出最优价值的建议，建议不应超过 3 条，每条不超过 30 个字。")

        return "\n".join(parts)
