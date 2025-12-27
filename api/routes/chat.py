from fastapi import APIRouter, HTTPException
from api.dependencies import graph_session
from api.models.chat import ChatRequest, ChatResponse
from api.models.response import ApiResponse, success_response

router = APIRouter()

@router.post(
    "/chat",
    summary="单次聊天完成",
    description="根据用户输入生成一次性助手回复，并写入对应 thread_id 的上下文。",
    tags=["Chat"],
    response_model=ApiResponse[ChatResponse],
)
async def chat(request: ChatRequest) -> ApiResponse[ChatResponse]:
    try:
        async with graph_session() as graph:
            config = {"configurable": {"thread_id": request.thread_id}}
            response_text = ""
            async for chunk, metadata in graph.astream(
                {"messages": [{"role": "user", "content": request.message}]},
                config,
                stream_mode="messages",
            ):
                node = metadata.get("langgraph_node", "")
                if node == "summarize":
                    continue
                if getattr(chunk, "type", None) == "tool":
                    continue
                if getattr(chunk, "content", None):
                    response_text += chunk.content
    except Exception as exc:  # pylint: disable=broad-except
        message = str(exc)
        if "temperature" in message.lower():
            raise HTTPException(
                status_code=400,
                detail="temperature 参数设置错误，建议使用默认值",
            ) from exc
        raise HTTPException(status_code=500, detail=f"聊天生成失败: {message}") from exc

    return success_response(ChatResponse(response=response_text, thread_id=request.thread_id))

__all__ = ["router"]
