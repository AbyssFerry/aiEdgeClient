from typing import Any
from pydantic import BaseModel, Field

class MessageRecord(BaseModel):
    """用于返回给前端的消息记录"""
    id: str | None = Field(default=None, description="消息ID")
    role: str = Field(..., description="消息角色")
    content: str = Field(..., description="消息内容")
    type: str | None = Field(default=None, description="消息类型")
    tool_calls: list[dict[str, Any]] | None = Field(default=None, description="工具调用信息")
    additional_kwargs: dict[str, Any] = Field(default_factory=dict, description="附加参数")

class ConversationHistoryResponse(BaseModel):
    """单个会话的历史消息响应"""
    thread_id: str = Field(..., description="会话线程ID")
    summary: str | None = Field(default=None, description="摘要内容")
    has_summary: bool = Field(default=False, description="是否有摘要")
    messages: list[MessageRecord] = Field(default_factory=list, description="消息列表")
