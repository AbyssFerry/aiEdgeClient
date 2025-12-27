from pydantic import BaseModel, Field

class ThreadInfo(BaseModel):
    """线程基本信息"""
    thread_id: str = Field(..., description="会话线程ID")
    last_checkpoint_id: str | None = Field(default=None, description="最后检查点ID")

class ThreadListResponse(BaseModel):
    """线程列表响应"""
    threads: list[ThreadInfo] = Field(default_factory=list, description="线程列表")
