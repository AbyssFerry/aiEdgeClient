from pydantic import BaseModel, Field

class ChatRequest(BaseModel):
    """聊天请求模型"""
    message: str = Field(..., description="用户输入的消息")
    thread_id: str = Field("default_thread", description="会话线程ID")

class ChatResponse(BaseModel):
    """聊天响应模型"""
    response: str = Field(..., description="回复内容")
    thread_id: str = Field(..., description="会话线程ID")
