"""日程数据模型"""
from datetime import datetime
from enum import Enum

from pydantic import BaseModel, Field


class RecurrenceType(str, Enum):
    """日程重复类型"""

    NONE = "none"
    DAILY = "daily"
    WEEKLY = "weekly"
    MONTHLY = "monthly"
    YEARLY = "yearly"


class ScheduleItem(BaseModel):
    """单个日程项"""

    title: str = Field(..., description="日程标题/事件名称")
    start_time: datetime | None = Field(None, description="开始时间")
    end_time: datetime | None = Field(None, description="结束时间")
    location: str | None = Field(None, description="地点")
    description: str | None = Field(None, description="详细描述")
    participants: list[str] = Field(default_factory=list, description="参与者列表")
    recurrence: RecurrenceType = Field(
        default=RecurrenceType.NONE, description="重复类型"
    )
    reminder_minutes: int | None = Field(None, description="提前提醒时间（分钟）")
    priority: str | None = Field(None, description="优先级: high/medium/low")
    raw_time_text: str | None = Field(
        None, description="原始时间文本（用于无法精确解析的情况）"
    )

    class Config:
        json_schema_extra = {
            "example": {
                "title": "项目评审会议",
                "start_time": "2024-01-22T14:00:00",
                "end_time": "2024-01-22T15:30:00",
                "location": "会议室A",
                "participants": ["张三", "李四"],
                "priority": "high",
            }
        }

    def format_display(self) -> str:
        """格式化显示"""
        lines = [f"**{self.title}**"]
        if self.start_time:
            time_str = self.start_time.strftime("%Y-%m-%d %H:%M")
            if self.end_time:
                time_str += f" - {self.end_time.strftime('%H:%M')}"
            lines.append(f"- 时间：{time_str}")
        elif self.raw_time_text:
            lines.append(f"- 时间：{self.raw_time_text}")
        if self.location:
            lines.append(f"- 地点：{self.location}")
        if self.participants:
            lines.append(f"- 参与者：{', '.join(self.participants)}")
        if self.priority:
            lines.append(f"- 优先级：{self.priority}")
        return "\n".join(lines)
