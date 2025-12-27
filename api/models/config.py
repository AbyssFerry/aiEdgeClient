"""配置相关的数据模型"""

from datetime import datetime
from pydantic import BaseModel, Field


class LLMInitRequest(BaseModel):
    """请求载体: 运行期写入 LLM 访问配置"""

    model: str = Field(..., min_length=1, description="LLM 模型名称")
    base_url: str = Field(..., min_length=1, description="LLM 服务基础 URL")
    api_key: str = Field(..., min_length=1, description="用于调用上游 LLM 的 API Key")
    temperature: float | None = Field(default=None, description="LLM 温度参数")


class LLMInitResponse(BaseModel):
    """响应: 模型初始化结果"""

    model_name: str = Field(..., description="当前使用的模型名称")
    initialized_at: datetime = Field(..., description="模型完成初始化的时间")
    reinitialized: bool = Field(..., description="是否为重新初始化")


__all__ = [
    "LLMInitRequest",
    "LLMInitResponse",
]
