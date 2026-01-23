"""提取结果和对话状态模型"""
from pydantic import BaseModel, Field

from .schedule import ScheduleItem
from .contact import ContactItem


class ExtractionResult(BaseModel):
    """提取结果统一模型"""

    success: bool = Field(..., description="解析是否成功")
    has_schedule: bool = Field(default=False, description="是否包含日程信息")
    has_contact: bool = Field(default=False, description="是否包含联系人信息")
    schedules: list[ScheduleItem] = Field(
        default_factory=list, description="提取到的日程列表"
    )
    contacts: list[ContactItem] = Field(
        default_factory=list, description="提取到的联系人列表"
    )
    error_message: str | None = Field(None, description="错误信息（如果失败）")
    confidence: float = Field(default=1.0, ge=0.0, le=1.0, description="提取置信度")
    raw_response: str | None = Field(None, description="AI 原始响应（用于调试）")
    needs_clarification: bool = Field(default=False, description="是否需要用户澄清")
    clarification_questions: list[str] = Field(
        default_factory=list, description="需要澄清的问题"
    )

    @property
    def has_any_data(self) -> bool:
        """是否提取到任何有效数据"""
        return self.has_schedule or self.has_contact

    @property
    def should_fallback_to_agent(self) -> bool:
        """是否应该回退到多轮对话 Agent"""
        return not self.success or (not self.has_any_data and not self.needs_clarification)


class ConversationState(BaseModel):
    """对话状态模型"""

    turn_count: int = Field(default=0, description="对话轮次")
    is_first_turn: bool = Field(default=True, description="是否是首轮对话")
    extraction_attempted: bool = Field(default=False, description="是否已尝试提取")
    extraction_result: ExtractionResult | None = Field(
        None, description="最近一次提取结果"
    )
    pending_schedules: list[ScheduleItem] = Field(
        default_factory=list, description="待确认的日程"
    )
    pending_contacts: list[ContactItem] = Field(
        default_factory=list, description="待确认的联系人"
    )
    confirmed_schedules: list[ScheduleItem] = Field(
        default_factory=list, description="已确认的日程"
    )
    confirmed_contacts: list[ContactItem] = Field(
        default_factory=list, description="已确认的联系人"
    )
    waiting_for_confirmation: bool = Field(
        default=False, description="是否正在等待用户确认"
    )
    context_summary: str | None = Field(None, description="上下文摘要")

    def mark_extraction_done(self, result: ExtractionResult) -> None:
        """标记提取完成"""
        self.extraction_attempted = True
        self.extraction_result = result
        self.is_first_turn = False
        self.turn_count += 1

        if result.has_schedule:
            self.pending_schedules.extend(result.schedules)
        if result.has_contact:
            self.pending_contacts.extend(result.contacts)

        if result.has_any_data:
            self.waiting_for_confirmation = True

    def confirm_pending(self) -> None:
        """确认待确认的数据"""
        self.confirmed_schedules.extend(self.pending_schedules)
        self.confirmed_contacts.extend(self.pending_contacts)
        self.pending_schedules = []
        self.pending_contacts = []
        self.waiting_for_confirmation = False

    def next_turn(self) -> None:
        """进入下一轮对话"""
        self.turn_count += 1
        self.is_first_turn = False
