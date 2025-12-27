"""工具定义模块"""

from langchain.tools import tool


@tool
def current_time(fmt: str = "%Y-%m-%d %H:%M:%S", tz: str = "local") -> str:
    """获取当前时间。
    参数:
    - fmt: 时间格式(默认"%Y-%m-%d %H:%M:%S")
    - tz: 时区。支持 "local"(本地), "UTC", 或 IANA 时区名称例如 "Asia/Shanghai"
    返回: 格式化后的当前时间字符串, 同时附加 ISO 时间。
    """
    from datetime import datetime, timezone
    try:
        if tz.lower() == "utc":
            now = datetime.now(timezone.utc)
        elif tz.lower() == "local":
            # 本地时间
            now = datetime.now().astimezone()
        else:
            try:
                from zoneinfo import ZoneInfo
                now = datetime.now(ZoneInfo(tz))
            except Exception:
                return f"无法解析时区 '{tz}'，请使用 'local'、'UTC' 或有效的 IANA 名称。"
    except Exception as e:
        return f"获取时间失败: {e}"

    formatted = now.strftime(fmt)
    return f"{formatted} (ISO: {now.isoformat()})"


# 导出工具列表
tools = [current_time]
tools_by_name = {t.name: t for t in tools}


__all__ = ["current_time", "tools", "tools_by_name"]
