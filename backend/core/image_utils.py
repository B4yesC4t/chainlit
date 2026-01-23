"""图片处理工具函数"""
import base64
from typing import Any

import chainlit as cl


def get_image_mime_type(path: str, default_mime: str | None = None) -> str:
    """根据文件路径获取 MIME 类型"""
    if default_mime and default_mime.startswith("image/"):
        return default_mime
    ext = path.lower().split(".")[-1] if path else "png"
    mime_types = {
        "png": "image/png",
        "jpg": "image/jpeg",
        "jpeg": "image/jpeg",
        "gif": "image/gif",
        "webp": "image/webp",
    }
    return mime_types.get(ext, "image/png")


async def build_message_content(message: cl.Message) -> list[dict[str, Any]] | str:
    """
    构建消息内容，支持文本和图片混合

    Args:
        message: Chainlit 消息对象

    Returns:
        纯文本字符串或包含文本和图片的列表
    """
    content: list[dict[str, Any]] = []

    # 添加文本内容
    if message.content and message.content.strip():
        content.append({"type": "text", "text": message.content})

    # 处理上传的文件（图片）
    if message.elements:
        for element in message.elements:
            # 检查是否为图片
            is_image = getattr(element, "type", None) == "image" or (
                hasattr(element, "mime")
                and element.mime
                and element.mime.startswith("image/")
            )

            if is_image and hasattr(element, "path") and element.path:
                try:
                    with open(element.path, "rb") as f:
                        image_data = base64.b64encode(f.read()).decode("utf-8")
                    mime_type = get_image_mime_type(
                        element.path, getattr(element, "mime", None)
                    )
                    content.append(
                        {
                            "type": "image_url",
                            "image_url": {"url": f"data:{mime_type};base64,{image_data}"},
                        }
                    )
                except Exception as e:
                    content.append(
                        {"type": "text", "text": f"[图片加载失败: {e}]"}
                    )

    # 如果只上传了图片没有文字，添加默认提示
    if content and all(c.get("type") == "image_url" for c in content):
        content.insert(0, {"type": "text", "text": "请分析这张图片中的内容"})

    # 如果只有纯文本，返回字符串
    if len(content) == 1 and content[0]["type"] == "text":
        return content[0]["text"]

    return content if content else message.content or ""
