"""联系人数据模型"""
from pydantic import BaseModel, Field


class ContactItem(BaseModel):
    """单个联系人"""

    name: str = Field(..., description="姓名")
    phone: str | None = Field(None, description="电话号码")
    email: str | None = Field(None, description="邮箱地址")
    company: str | None = Field(None, description="公司/组织")
    department: str | None = Field(None, description="部门")
    title: str | None = Field(None, description="职位")
    address: str | None = Field(None, description="地址")
    notes: str | None = Field(None, description="备注")

    class Config:
        json_schema_extra = {
            "example": {
                "name": "张三",
                "phone": "13800138000",
                "email": "zhangsan@example.com",
                "company": "ABC科技有限公司",
                "title": "产品经理",
            }
        }

    def format_display(self) -> str:
        """格式化显示"""
        lines = [f"**{self.name}**"]
        if self.phone:
            lines.append(f"- 电话：{self.phone}")
        if self.email:
            lines.append(f"- 邮箱：{self.email}")
        if self.company:
            lines.append(f"- 公司：{self.company}")
        if self.title:
            lines.append(f"- 职位：{self.title}")
        if self.department:
            lines.append(f"- 部门：{self.department}")
        if self.address:
            lines.append(f"- 地址：{self.address}")
        return "\n".join(lines)
