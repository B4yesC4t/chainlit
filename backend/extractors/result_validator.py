"""提取结果校验器"""
from models.extraction import ExtractionResult
from models.schedule import ScheduleItem
from models.contact import ContactItem


class ResultValidator:
    """提取结果校验器"""

    @staticmethod
    def validate(result: ExtractionResult) -> ExtractionResult:
        """
        校验提取结果的完整性

        Args:
            result: 提取结果

        Returns:
            校验后的提取结果（可能修改 needs_clarification 等字段）
        """
        if not result.success:
            return result

        # 检查日程的完整性
        incomplete_schedules = []
        for schedule in result.schedules:
            issues = ResultValidator._check_schedule_completeness(schedule)
            if issues:
                incomplete_schedules.extend(issues)

        # 检查联系人的完整性
        incomplete_contacts = []
        for contact in result.contacts:
            issues = ResultValidator._check_contact_completeness(contact)
            if issues:
                incomplete_contacts.extend(issues)

        # 如果有不完整的数据，标记需要澄清
        clarification_questions = incomplete_schedules + incomplete_contacts
        if clarification_questions:
            result.needs_clarification = True
            result.clarification_questions = clarification_questions

        return result

    @staticmethod
    def _check_schedule_completeness(schedule: ScheduleItem) -> list[str]:
        """检查日程的完整性"""
        issues = []

        # 必须有标题
        if not schedule.title or schedule.title.strip() == "":
            issues.append("日程缺少标题，请提供事件名称")

        # 必须有时间信息
        if not schedule.start_time and not schedule.raw_time_text:
            issues.append(f"日程「{schedule.title}」缺少时间信息，请提供具体时间")
        elif schedule.raw_time_text and not schedule.start_time:
            # 有原始时间文本但没有精确时间，需要确认
            issues.append(
                f"日程「{schedule.title}」的时间「{schedule.raw_time_text}」"
                "不够精确，请确认具体日期和时间"
            )

        return issues

    @staticmethod
    def _check_contact_completeness(contact: ContactItem) -> list[str]:
        """检查联系人的完整性"""
        issues = []

        # 必须有姓名
        if not contact.name or contact.name.strip() == "":
            issues.append("联系人缺少姓名")

        # 至少有一种联系方式
        if not contact.phone and not contact.email:
            issues.append(f"联系人「{contact.name}」缺少联系方式（电话或邮箱）")

        return issues

    @staticmethod
    def is_ready_for_confirmation(result: ExtractionResult) -> bool:
        """
        判断提取结果是否可以展示给用户确认

        条件：
        1. 提取成功
        2. 有有效数据（日程或联系人）
        3. 不需要澄清，或者虽然需要澄清但已有基本数据可展示
        """
        if not result.success:
            return False

        if not result.has_any_data:
            return False

        # 有数据就可以展示，即使需要澄清
        return True

    @staticmethod
    def get_confirmation_summary(result: ExtractionResult) -> str:
        """生成确认摘要文本"""
        parts = []

        if result.has_schedule and result.schedules:
            parts.append(f"识别到 {len(result.schedules)} 个日程")
            for i, schedule in enumerate(result.schedules, 1):
                parts.append(f"\n{i}. {schedule.format_display()}")

        if result.has_contact and result.contacts:
            if parts:
                parts.append("\n")
            parts.append(f"识别到 {len(result.contacts)} 个联系人")
            for i, contact in enumerate(result.contacts, 1):
                parts.append(f"\n{i}. {contact.format_display()}")

        if result.needs_clarification and result.clarification_questions:
            parts.append("\n\n⚠️ 需要确认以下信息：")
            for q in result.clarification_questions:
                parts.append(f"\n- {q}")

        return "".join(parts)
