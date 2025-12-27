from fastapi import APIRouter
from api.dependencies import graph_session
from api.models.summary import SummaryRequest, SummaryResponse
from api.models.response import ApiResponse, success_response

router = APIRouter()

@router.post(
    "/summary",
    summary="获取缓存的对话摘要",
    description="读取指定 thread_id 的最新摘要，如果不存在则返回占位信息。",
    tags=["Summary"],
    response_model=ApiResponse[SummaryResponse],
)
async def get_summary(request: SummaryRequest) -> ApiResponse[SummaryResponse]:
    async with graph_session() as graph:
        config = {"configurable": {"thread_id": request.thread_id}}
        state = await graph.aget_state(config)
    summary = state.values.get("summary", "")
    has_summary = bool(summary)
    if not summary:
        summary = "暂无对话摘要。"
    return success_response(
        SummaryResponse(summary=summary, thread_id=request.thread_id, has_summary=has_summary)
    )

__all__ = ["router"]
