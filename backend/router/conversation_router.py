"""对话路由器"""

import logging
import os
from enum import Enum
from typing import Any, AsyncGenerator

from core.llm_client import LLMClient

# Configure logger
logger = logging.getLogger(__name__)
from models.extraction import ConversationState, ExtractionResult
from extractors.schedule_extractor import ScheduleExtractor
from extractors.result_validator import ResultValidator
from extractors.prompts import CONVERSATION_AGENT_PROMPT
from agents.conversation_agent import ConversationAgent
from agents.claude_agent_client import ClaudeAgentClient, ClaudeSessionState, AgentMessage

# Feature flag for Claude Agent SDK
USE_CLAUDE_AGENT_SDK = os.getenv("USE_CLAUDE_AGENT_SDK", "true").lower() == "true"


class RouteDecision(str, Enum):
    """路由决策"""

    EXTRACTOR = "extractor"  # 使用提取器
    AGENT = "agent"  # 使用多轮对话 Agent
    CONFIRMATION = "confirmation"  # 等待用户确认


class ConversationRouter:
    """对话路由器"""

    def __init__(self, llm_client: LLMClient | None = None):
        self.llm_client = llm_client or LLMClient()
        self.extractor = ScheduleExtractor(self.llm_client)
        self.validator = ResultValidator()
        # Keep old agent for fallback
        self.agent = ConversationAgent(self.llm_client)

        # Claude Agent SDK client for multi-turn conversations
        if USE_CLAUDE_AGENT_SDK:
            self.claude_agent = ClaudeAgentClient(
                system_prompt=CONVERSATION_AGENT_PROMPT.format(context_info="{context_info}"),
                allowed_tools=["WebSearch", "Skill"],
                permission_mode="acceptEdits"
            )
        else:
            self.claude_agent = None

    def decide_route(self, state: ConversationState) -> RouteDecision:
        """
        根据对话状态决定路由

        Args:
            state: 当前对话状态

        Returns:
            RouteDecision: 路由决策
        """
        logger.debug(f"[Router] decide_route: is_first_turn={state.is_first_turn}, extraction_attempted={state.extraction_attempted}, waiting_for_confirmation={state.waiting_for_confirmation}")

        # 首轮对话且未尝试提取：使用提取器
        if state.is_first_turn and not state.extraction_attempted:
            logger.debug("[Router] Decision: EXTRACTOR (first turn, no extraction attempted)")
            return RouteDecision.EXTRACTOR

        # 正在等待确认：继续确认流程
        if state.waiting_for_confirmation:
            logger.debug("[Router] Decision: CONFIRMATION (waiting for user confirmation)")
            return RouteDecision.CONFIRMATION

        # 其他情况：使用 Agent
        logger.debug("[Router] Decision: AGENT (multi-turn conversation)")
        return RouteDecision.AGENT

    async def route_and_process(
        self,
        content: str | list[dict[str, Any]],
        history: list[dict[str, Any]],
        state: ConversationState,
        claude_session: ClaudeSessionState | None = None,
    ) -> tuple[RouteDecision, ExtractionResult | AsyncGenerator[AgentMessage | str, None]]:
        """
        路由并处理用户消息

        Args:
            content: 用户输入
            history: 对话历史
            state: 对话状态

        Returns:
            Tuple[RouteDecision, response]: 路由决策和响应
        """
        decision = self.decide_route(state)

        if decision == RouteDecision.EXTRACTOR:
            # 使用提取器
            result = await self.extractor.extract(content, history if history else None)

            # 校验结果
            result = self.validator.validate(result)

            # 更新状态
            state.mark_extraction_done(result)

            # 如果提取失败或没有数据，回退到 Agent
            if result.should_fallback_to_agent:
                return RouteDecision.AGENT, self._get_agent_response(
                    content, history, state, claude_session
                )

            return decision, result

        elif decision == RouteDecision.CONFIRMATION:
            # 检查用户是否确认
            is_confirmed = self._check_user_confirmation(content)

            if is_confirmed:
                # 确认数据
                state.confirm_pending()
                # 生成确认响应，然后继续对话
                return decision, self._get_confirmation_response(
                    state,
                    user_confirmed=True,
                    user_message=content if isinstance(content, str) else None,
                    history=history,
                    claude_session=claude_session,
                )
            else:
                # 用户取消或修改
                state.waiting_for_confirmation = False
                return RouteDecision.AGENT, self._get_agent_response(
                    content, history, state, claude_session
                )

        else:
            # 使用 Agent
            state.next_turn()
            return decision, self._get_agent_response(
                content, history, state, claude_session
            )

    def _get_agent_response(
        self,
        content: str | list[dict[str, Any]],
        history: list[dict[str, Any]],
        state: ConversationState,
        claude_session: ClaudeSessionState | None,
    ) -> AsyncGenerator[AgentMessage | str, None]:
        """Get agent response using Claude SDK or fallback to original agent"""
        if USE_CLAUDE_AGENT_SDK and self.claude_agent and claude_session:
            logger.debug("[Router] Using Claude Agent SDK for response")
            return self.claude_agent.process(content, history, state, claude_session)
        else:
            logger.debug(f"[Router] Using original ConversationAgent for response (USE_CLAUDE_AGENT_SDK={USE_CLAUDE_AGENT_SDK})")
            return self.agent.process(content, history, state)

    def _get_confirmation_response(
        self,
        state: ConversationState,
        user_confirmed: bool,
        user_message: str | None,
        history: list[dict[str, Any]],
        claude_session: ClaudeSessionState | None,
    ) -> AsyncGenerator[AgentMessage | str, None]:
        """Get confirmation response using Claude SDK or fallback to original agent"""
        if USE_CLAUDE_AGENT_SDK and self.claude_agent and claude_session:
            return self.claude_agent.generate_confirmation_response(
                state, user_confirmed, user_message, history, claude_session
            )
        else:
            return self.agent.generate_confirmation_response(
                state, user_confirmed, user_message
            )

    def _check_user_confirmation(self, content: str | list[dict[str, Any]]) -> bool:
        """检查用户是否确认"""
        if isinstance(content, list):
            # 多模态内容，提取文本
            text_parts = [c.get("text", "") for c in content if c.get("type") == "text"]
            text = " ".join(text_parts)
        else:
            text = content

        text = text.lower().strip()

        # 确认关键词
        confirm_keywords = ["确认", "是的", "对", "好的", "没问题", "确定", "ok", "yes", "好"]
        # 取消关键词
        cancel_keywords = ["取消", "不", "否", "修改", "错了", "不对", "重新"]

        for keyword in cancel_keywords:
            if keyword in text:
                return False

        for keyword in confirm_keywords:
            if keyword in text:
                return True

        # 默认不确认
        return False

    def get_agent_response(
        self,
        content: str | list[dict[str, Any]],
        history: list[dict[str, Any]],
        state: ConversationState,
        claude_session: ClaudeSessionState | None,
    ) -> AsyncGenerator[AgentMessage | str, None]:
        """Public method to get agent response (used by action callbacks)"""
        return self._get_agent_response(content, history, state, claude_session)

    def get_extraction_display(self, result: ExtractionResult) -> dict[str, Any]:
        """
        获取提取结果的展示数据（用于前端渲染卡片）

        Args:
            result: 提取结果

        Returns:
            包含展示数据的字典
        """
        return {
            "success": result.success,
            "has_schedule": result.has_schedule,
            "has_contact": result.has_contact,
            "schedules": [s.model_dump() for s in result.schedules],
            "contacts": [c.model_dump() for c in result.contacts],
            "confidence": result.confidence,
            "needs_clarification": result.needs_clarification,
            "clarification_questions": result.clarification_questions,
            "summary": self.validator.get_confirmation_summary(result),
        }
