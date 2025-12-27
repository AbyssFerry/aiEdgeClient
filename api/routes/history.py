import json
from fastapi import APIRouter, HTTPException
from api.dependencies import graph_session
from api.models.history import ConversationHistoryResponse, MessageRecord
from api.models.response import ApiResponse, success_response

router = APIRouter()

def _normalize_content(content):
    if isinstance(content, str):
        return content
    if isinstance(content, list):
        parts = []
        for item in content:
            if isinstance(item, dict):
                if "text" in item and item["text"]:
                    parts.append(str(item["text"]))
                elif "data" in item:
                    parts.append(json.dumps(item["data"], ensure_ascii=False))
                else:
                    parts.append(json.dumps(item, ensure_ascii=False))
            else:
                parts.append(str(item))
        return "".join(parts)
    if isinstance(content, (dict, tuple, set)):
        try:
            return json.dumps(content, ensure_ascii=False)
        except TypeError:
            return str(content)
    return "" if content is None else str(content)

def _serialize_message(message):
    role = getattr(message, "type", message.__class__.__name__.lower())
    tool_calls = getattr(message, "tool_calls", None)
    additional_kwargs = getattr(message, "additional_kwargs", {}) or {}
    return MessageRecord(
        id=getattr(message, "id", None),
        role=role,
        content=_normalize_content(getattr(message, "content", "")),
        type=role,
        tool_calls=tool_calls or None,
        additional_kwargs=additional_kwargs,
    )

@router.get(
    "/threads/{thread_id}/messages",
    summary="检索会话历史记录",
    description="返回指定 thread_id 的全部消息（过滤 summarize 节点和 tool 调用）。",
    tags=["History"],
    response_model=ApiResponse[ConversationHistoryResponse],
)
async def get_thread_history(thread_id: str) -> ApiResponse[ConversationHistoryResponse]:
    async with graph_session() as graph:
        config = {"configurable": {"thread_id": thread_id}}
        try:
            state = await graph.aget_state(config)
        except Exception:
            raise HTTPException(status_code=404, detail="未找到该会话") from None
    if not state or not state.values:
        raise HTTPException(status_code=404, detail="未找到该会话")
    messages = state.values.get("messages") or []
    summary = state.values.get("summary") or None
    serialized = [_serialize_message(m) for m in messages]
    serialized = [
        m
        for m in serialized
        if m.additional_kwargs.get("langgraph_node") != "summarize"
        and m.role != "tool"
    ]
    return success_response(ConversationHistoryResponse(
        thread_id=thread_id,
        summary=summary,
        has_summary=bool(summary),
        messages=serialized,
    ))

__all__ = ["router"]
