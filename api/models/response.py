from typing import Any, Generic, Optional, TypeVar
from pydantic import BaseModel, Field

T = TypeVar("T")

class ApiResponse(BaseModel, Generic[T]):
    """统一API响应格式"""
    code: int = Field(200, description="业务状态码，非HTTP状态码")
    message: str = Field("success", description="响应消息")
    data: Optional[T] = Field(None, description="响应数据")


def success_response(data: Any = None, message: str = "success") -> ApiResponse:
    """成功响应"""
    return ApiResponse(code=200, message=message, data=data)

def error_response(code: int, message: str, data: Any = None) -> ApiResponse:
    """通用错误响应"""
    return ApiResponse(code=code, message=message, data=data)

"""
HTTP 标准状态码（基础通用）
400 Bad Request：请求参数错误（格式非法、必填项缺失）
401 Unauthorized：未授权（token 失效、未传鉴权信息）
403 Forbidden：权限不足（无接口访问权限、操作越权）
404 Not Found：资源不存在（接口路径错误、请求资源未找到）
405 Method Not Allowed：请求方法错误（如 GET 用成 POST）
408 Request Timeout：请求超时（服务响应慢、网络延迟）
429 Too Many Requests：请求过于频繁（触发限流）
500 Internal Server Error：服务端内部错误（后端逻辑异常）
502 Bad Gateway：网关错误（服务路由异常）
503 Service Unavailable：服务不可用（服务下线、维护中）
504 Gateway Timeout：网关超时（后端服务无响应）
"""