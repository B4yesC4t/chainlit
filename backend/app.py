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


def format_data_context(all_schedules: list, all_contacts: list) -> str:
    """格式化日程和联系人数据为上下文字符串"""
    context_parts = []

    if all_schedules:
        schedule_lines = []
        for i, s in enumerate(all_schedules, 1):
            title = s.get("title") or s.get("name", "未命名")
            time_info = s.get("startTime") or s.get("start_time") or s.get("rawTimeText") or s.get("raw_time_text") or ""
            location = s.get("location", "")
            line = f"  {i}. {title}"
            if time_info:
                line += f" - {time_info}"
            if location:
                line += f" @ {location}"
            schedule_lines.append(line)
        context_parts.append(f"【当前日程列表】共 {len(all_schedules)} 条:\n" + "\n".join(schedule_lines))

    if all_contacts:
        contact_lines = []
        for i, c in enumerate(all_contacts, 1):
            name = c.get("name", "未命名")
            phone = c.get("phone", "")
            company = c.get("company", "")
            line = f"  {i}. {name}"
            if phone:
                line += f" - {phone}"
            if company:
                line += f" ({company})"
            contact_lines.append(line)
        context_parts.append(f"【当前联系人列表】共 {len(all_contacts)} 条:\n" + "\n".join(contact_lines))

    if not context_parts:
        return "【当前无日程和联系人记录】"

    return "\n\n".join(context_parts)


@cl.action_callback("confirm_schedule")
async def on_confirm_schedule(action: cl.Action):
    """处理日程确认回调"""
    history = cl.user_session.get("history")
    state: ConversationState = cl.user_session.get("conversation_state")
    claude_session: ClaudeSessionState = cl.user_session.get("claude_session")

    payload = action.payload
    confirmed_item = payload.get("confirmed_item", {})
    all_schedules = payload.get("all_schedules", [])
    all_contacts = payload.get("all_contacts", [])

    schedule_title = confirmed_item.get("title", "未命名日程")

    # 格式化数据上下文
    data_context = format_data_context(all_schedules, all_contacts)

    # 添加确认信息和数据上下文到历史
    history.append({
        "role": "user",
        "content": f"[系统事件: 用户已确认添加日程「{schedule_title}」]\n\n{data_context}"
    })

    # 使用 agent 生成响应
    msg = cl.Message(content="")

    # 构建已确认日程的详细信息
    schedule_details = [f"标题：{schedule_title}"]
    if confirmed_item.get("startTime") or confirmed_item.get("start_time"):
        schedule_details.append(f"时间：{confirmed_item.get('startTime') or confirmed_item.get('start_time')}")
    if confirmed_item.get("endTime") or confirmed_item.get("end_time"):
        schedule_details.append(f"结束时间：{confirmed_item.get('endTime') or confirmed_item.get('end_time')}")
    if confirmed_item.get("location"):
        schedule_details.append(f"地点：{confirmed_item.get('location')}")
    if confirmed_item.get("participants"):
        participants = confirmed_item.get("participants")
        if isinstance(participants, list):
            schedule_details.append(f"参与者：{', '.join(participants)}")
        else:
            schedule_details.append(f"参与者：{participants}")
    if confirmed_item.get("notes") or confirmed_item.get("description"):
        schedule_details.append(f"备注：{confirmed_item.get('notes') or confirmed_item.get('description')}")

    schedule_info = "\n".join(schedule_details)

    try:
        prompt = f"""用户刚刚确认添加了日程，详细信息如下：

{schedule_info}

        1. 如果日程有明确讨论主题、公司等信息，在互联网上搜索相关信息，为用户准备日程沟通材料和思路。
        2. 结合用户已有的联系人、日程信息信息，给出对用户有用的建议。不要帮用户安排行程、地址等，要和联系人、日程、业务、公司等相关。
        3. 确保结合用户已有记录，给出最优价值的建议，建议不应超过 3 条，每条不超过 30 个字。

        参考用户当前已有日程和联系人：

{data_context}

"""

        response = router.get_agent_response(prompt, history, state, claude_session)

        full_response = ""
        async for item in response:
            if isinstance(item, AgentMessage):
                if item.type == "text":
                    full_response += item.content
                    await msg.stream_token(item.content)
            elif isinstance(item, str):
                full_response += item
                await msg.stream_token(item)

        history.append({"role": "assistant", "content": full_response})
        await msg.send()

    except Exception as e:
        logger.error(f"处理日程确认时发生错误: {e}")
        msg.content = f"日程「{schedule_title}」已添加！您目前共有 {len(all_schedules)} 条日程。还有什么可以帮你的吗？"
        history.append({"role": "assistant", "content": msg.content})
        await msg.send()

    # 更新会话状态
    cl.user_session.set("history", history)
    cl.user_session.set("conversation_state", state)
    cl.user_session.set("claude_session", claude_session)


@cl.action_callback("confirm_contact")
async def on_confirm_contact(action: cl.Action):
    """处理联系人确认回调"""
    history = cl.user_session.get("history")
    state: ConversationState = cl.user_session.get("conversation_state")
    claude_session: ClaudeSessionState = cl.user_session.get("claude_session")

    payload = action.payload
    confirmed_item = payload.get("confirmed_item", {})
    is_update = payload.get("updated", False)
    all_contacts = payload.get("all_contacts", [])
    all_schedules = payload.get("all_schedules", [])

    contact_name = confirmed_item.get("name", "未命名联系人")
    action_text = "更新" if is_update else "添加"

    # 格式化数据上下文
    data_context = format_data_context(all_schedules, all_contacts)

    # 添加确认信息和数据上下文到历史
    history.append({
        "role": "user",
        "content": f"[系统事件: 用户已确认{action_text}联系人「{contact_name}」]\n\n{data_context}"
    })

    # 使用 agent 生成响应
    msg = cl.Message(content="")

    # 构建已确认联系人的详细信息
    contact_details = [f"姓名：{contact_name}"]
    if confirmed_item.get("phone"):
        contact_details.append(f"电话：{confirmed_item.get('phone')}")
    if confirmed_item.get("email"):
        contact_details.append(f"邮箱：{confirmed_item.get('email')}")
    if confirmed_item.get("company"):
        contact_details.append(f"公司：{confirmed_item.get('company')}")
    if confirmed_item.get("position") or confirmed_item.get("title"):
        contact_details.append(f"职位：{confirmed_item.get('position') or confirmed_item.get('title')}")
    if confirmed_item.get("department"):
        contact_details.append(f"部门：{confirmed_item.get('department')}")
    if confirmed_item.get("address"):
        contact_details.append(f"地址：{confirmed_item.get('address')}")
    if confirmed_item.get("notes") or confirmed_item.get("description"):
        contact_details.append(f"备注：{confirmed_item.get('notes') or confirmed_item.get('description')}")

    contact_info = "\n".join(contact_details)

    try:
        prompt = f"""用户刚刚确认{action_text}了联系人，详细信息如下：

{contact_info}

        1. 使用 skill： person-profile-analyzer 分析联系人信息，并生成分析报告。
        2. 根据查询到的联系人信息，以及用户已有的联系人、日程信息信息，给出对用户有用的建议。
        3. 确保结合用户已有记录，给出最优价值的建议，建议不应超过 3 条，每条不超过 30 个字。

        以下为用户已有的联系人、日程信息：

{data_context}
"""

        response = router.get_agent_response(prompt, history, state, claude_session)

        full_response = ""
        async for item in response:
            if isinstance(item, AgentMessage):
                if item.type == "text":
                    full_response += item.content
                    await msg.stream_token(item.content)
            elif isinstance(item, str):
                full_response += item
                await msg.stream_token(item)

        history.append({"role": "assistant", "content": full_response})
        await msg.send()

    except Exception as e:
        logger.error(f"处理联系人确认时发生错误: {e}")
        msg.content = f"联系人「{contact_name}」已{action_text}！您目前共有 {len(all_contacts)} 位联系人。还有什么可以帮你的吗？"
        history.append({"role": "assistant", "content": msg.content})
        await msg.send()

    # 更新会话状态
    cl.user_session.set("history", history)
    cl.user_session.set("conversation_state", state)
    cl.user_session.set("claude_session", claude_session)
