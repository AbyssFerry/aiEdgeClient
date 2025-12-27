from pydantic import BaseModel, Field
from typing import Literal

class SSEStartEvent(BaseModel):
    """SSE 开始事件"""
    status: Literal["connected"] = Field(..., description="连接状态")
    timestamp: str = Field(..., description="时间戳")
    thread_id: str = Field(..., description="会话线程ID")

class SSEMessageEvent(BaseModel):
    """SSE 消息事件"""
    content: str = Field(..., description="消息内容")
    timestamp: str = Field(..., description="时间戳")
    thread_id: str = Field(..., description="会话线程ID")

class SSEPingEvent(BaseModel):
    """SSE 心跳事件"""
    status: Literal["ping"] = Field(..., description="心跳状态")
    timestamp: str = Field(..., description="时间戳")
    thread_id: str = Field(..., description="会话线程ID")

class SSEEndEvent(BaseModel):
    """SSE 结束事件"""
    status: Literal["completed", "error_completed"] = Field(..., description="完成状态")
    timestamp: str = Field(..., description="时间戳")
    thread_id: str = Field(..., description="会话线程ID")

class SSEErrorEvent(BaseModel):
    """SSE 错误事件"""
    code: int = Field(..., description="错误代码")
    message: str = Field(..., description="错误信息")
    timestamp: str = Field(..., description="时间戳")
    thread_id: str = Field(..., description="会话线程ID")

__all__ = [
    "SSEStartEvent",
    "SSEMessageEvent",
    "SSEPingEvent",
    "SSEEndEvent",
    "SSEErrorEvent",
]
