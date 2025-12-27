from pydantic import BaseModel, Field

class SummaryRequest(BaseModel):
    """摘要请求模型"""
    thread_id: str = Field("default_thread", description="会话线程ID")

class SummaryResponse(BaseModel):
    """摘要响应模型"""
    summary: str = Field(..., description="摘要内容")
    thread_id: str = Field(..., description="会话线程ID")
    has_summary: bool = Field(..., description="是否有摘要")
