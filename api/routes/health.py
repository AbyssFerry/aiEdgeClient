from fastapi import APIRouter
from api.models.response import ApiResponse, success_response

router = APIRouter()

@router.get(
    "/health",
    summary="服务健康检查",
    description="用于负载均衡或监控确认 API 服务是否存活。",
    tags=["System"],
    response_model=ApiResponse[dict],
)
async def health() -> ApiResponse[dict]:
    return success_response({"status": "ok"})

__all__ = ["router"]
