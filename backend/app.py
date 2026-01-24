"""
Chainlit 聊天应用主入口
模块化架构版本
"""

import logging
import chainlit as cl
from dotenv import load_dotenv

# Configure logging for debug
logging.basicConfig(
    level=logging.DEBUG,
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
)
logger = logging.getLogger(__name__)

from core.llm_client import LLMClient
from core.image_utils import build_message_content
from models.extraction import ConversationState, ExtractionResult
from router.conversation_router import ConversationRouter, RouteDecision
from extractors.result_validator import ResultValidator
from agents.claude_agent_client import ClaudeSessionState, AgentMessage

# 加载环境变量
load_dotenv()

# 初始化全局组件
llm_client = LLMClient()
router = ConversationRouter(llm_client)


@cl.on_chat_start
async def on_chat_start():
    """初始化新会话"""
    # 初始化对话历史
    cl.user_session.set("history", [])

    # 初始化对话状态
    state = ConversationState()
    cl.user_session.set("conversation_state", state)

    # 初始化 Claude Agent SDK 会话状态
    claude_session = ClaudeSessionState()
    cl.user_session.set("claude_session", claude_session)

    await cl.Message(
        content=(
            "你好！我是你的个人秘书助手。\n\n"
            "我可以帮你：\n"
            "- 从文字或图片中提取日程安排\n"
            "- 识别和整理联系人信息\n"
            "- 规划和管理你的日程\n\n"
            "请发送你的日程信息或联系人信息，我来帮你整理！"
        )
    ).send()


@cl.on_message
async def on_message(message: cl.Message):
    """处理用户消息"""
    history = cl.user_session.get("history")
    state: ConversationState = cl.user_session.get("conversation_state")
    claude_session: ClaudeSessionState = cl.user_session.get("claude_session")

    # 构建消息内容（支持图片）
    user_content = await build_message_content(message)

    # 添加到历史
    history.append({"role": "user", "content": user_content})

    # 路由处理（传递 claude_session 用于 Claude Agent SDK）
    decision, response = await router.route_and_process(
        user_content, history, state, claude_session
    )

    # 创建响应消息
    msg = cl.Message(content="")

    try:
        if decision == RouteDecision.EXTRACTOR:
            # 提取器返回结构化结果
            if isinstance(response, ExtractionResult):
                await handle_extraction_result(response, state, msg, history)
        else:
            # Agent 返回流式响应 (AgentMessage 或 str)
            full_response = ""
            current_step = None

            async for item in response:
                # 处理 AgentMessage 对象 (来自 Claude Agent SDK)
                if isinstance(item, AgentMessage):
                    if item.type == "text":
                        full_response += item.content
                        await msg.stream_token(item.content)

                    elif item.type == "thinking":
                        # 显示思考过程
                        if current_step:
                            await current_step.send()
                        current_step = cl.Step(name="思考中", type="llm")
                        current_step.output = item.content
                        await current_step.send()
                        current_step = None

                    elif item.type == "tool_use":
                        # 显示工具调用
                        tool_name = item.metadata.get("tool_name", "工具")
                        if current_step:
                            await current_step.send()
                        current_step = cl.Step(name=f"调用 {tool_name}", type="tool")
                        current_step.input = str(item.metadata.get("tool_input", {}))
                        await current_step.stream_token(f"正在调用 {tool_name}...")

                    elif item.type == "tool_result":
                        # 显示工具结果
                        if current_step:
                            current_step.output = item.content
                            await current_step.send()
                            current_step = None

                # 兼容旧的字符串格式 (来自原 ConversationAgent)
                elif isinstance(item, str):
                    full_response += item
                    await msg.stream_token(item)

            # 确保最后的 step 被发送
            if current_step:
                await current_step.send()

            history.append({"role": "assistant", "content": full_response})
            await msg.send()

    except Exception as e:
        msg.content = f"处理时发生错误：{e!s}"
        history.append({"role": "assistant", "content": msg.content})
        await msg.send()

    # 更新会话状态
    cl.user_session.set("history", history)
    cl.user_session.set("conversation_state", state)
    cl.user_session.set("claude_session", claude_session)


async def handle_extraction_result(
    result: ExtractionResult,
    state: ConversationState,
    msg: cl.Message,
    history: list,
):
    """处理提取结果，只渲染卡片"""
    if ResultValidator.is_ready_for_confirmation(result):
        # 构建卡片元素
        elements = []

        # 日程卡片
        for i, schedule in enumerate(result.schedules):
            card_data = {
                "type": "schedule",
                "index": i,
                "data": schedule.model_dump(mode="json"),
            }
            elements.append(
                cl.CustomElement(
                    name="schedule_card",
                    props=card_data,
                    display="inline",
                )
            )

        # 联系人卡片
        for i, contact in enumerate(result.contacts):
            card_data = {
                "type": "contact",
                "index": i,
                "data": contact.model_dump(mode="json"),
            }
            elements.append(
                cl.CustomElement(
                    name="contact_card",
                    props=card_data,
                    display="inline",
                )
            )

        if elements:
            # 只发送卡片，不发送文字消息
            msg.content = ""
            msg.elements = elements
            await msg.send()

            # 记录到历史（用于上下文）
            summary = ResultValidator.get_confirmation_summary(result)
            history.append({"role": "assistant", "content": f"[已展示卡片] {summary}"})

    else:
        # 没有有效数据，使用 Agent 响应
        msg.content = (
            "我没有在你的输入中找到明确的日程或联系人信息。\n"
            "你可以：\n"
            "- 发送包含时间、地点的日程信息\n"
            "- 发送联系人的姓名、电话、邮箱\n"
            "- 上传包含这些信息的图片\n\n"
            "或者告诉我你需要什么帮助？"
        )
        history.append({"role": "assistant", "content": msg.content})
        await msg.send()


@cl.on_stop
async def on_stop():
    """处理用户停止生成"""
    await cl.Message(content="响应生成已停止。").send()
