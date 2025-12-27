from fastapi import APIRouter
from fastapi.responses import StreamingResponse
from pydantic import BaseModel, Field
from typing import Literal, Union
from api.dependencies import graph_session
from api.models.chat import ChatRequest
from api.models.sse import (
    SSEStartEvent,
    SSEMessageEvent,
    SSEEndEvent,
    SSEErrorEvent,
    SSEPingEvent,
)
import asyncio
from datetime import datetime


class ChatStreamServerSentEvent(BaseModel):
    """单个事件负载，通过 SSE 流发送。"""

    event: Literal["start", "message", "ping", "error", "end"] = Field(
        ..., description="SSE 事件类型。"
    )
    data: Union[
        SSEStartEvent,
        SSEMessageEvent,
        SSEPingEvent,
        SSEErrorEvent,
        SSEEndEvent,
    ] = Field(
        ..., description="序列化为 SSE 数据字段的事件负载。"
    )


CHAT_STREAM_EVENT_SCHEMA = ChatStreamServerSentEvent.model_json_schema(
    ref_template="#/components/schemas/{model}"
)

CHAT_STREAM_SINGLE_EVENT_EXAMPLES = {
    "start": (
        "event: start\n"
        "data: {\"status\": \"connected\", \"timestamp\": \"2024-01-01T00:00:00Z\", \"thread_id\": \"thread_demo\"}\n\n"
    ),
    "message": (
        "event: message\n"
        "data: {\"content\": \"Hi there\", \"timestamp\": \"2024-01-01T00:00:01Z\", \"thread_id\": \"thread_demo\"}\n\n"
    ),
    "ping": (
        "event: ping\n"
        "data: {\"status\": \"ping\", \"timestamp\": \"2024-01-01T00:00:05Z\", \"thread_id\": \"thread_demo\"}\n\n"
    ),
    "error": (
        "event: error\n"
        "data: {\"code\": 1004, \"message\": \"流式处理失败\", \"timestamp\": \"2024-01-01T00:00:03Z\", \"thread_id\": \"thread_demo\"}\n\n"
    ),
    "end": (
        "event: end\n"
        "data: {\"status\": \"completed\", \"timestamp\": \"2024-01-01T00:00:02Z\", \"thread_id\": \"thread_demo\"}\n\n"
    ),
}

CHAT_STREAM_EXAMPLE_SUMMARIES = {
    "start": "连接已建立，SSE 准备就绪",
    "message": "助手发送聊天消息块",
    "ping": "保持连接的心跳帧",
    "error": "服务器报告可恢复的错误",
    "end": "会话流已完成",
}

CHAT_STREAM_RESPONSES = {
    200: {
        "summary": "Chat SSE envelope",
        "description": "SSE stream that emits start/message/ping/error/end events as chat progresses.",
        "content": {
            "text/event-stream": {
                "schema": CHAT_STREAM_EVENT_SCHEMA,
                "examples": {
                    name: {
                        "summary": CHAT_STREAM_EXAMPLE_SUMMARIES[name],
                        "value": payload,
                    }
                    for name, payload in CHAT_STREAM_SINGLE_EVENT_EXAMPLES.items()
                },
            }
        },
    }
}

router = APIRouter()

@router.post(
    "/chat/stream",
    summary="流式聊天完成（SSE）",
    description="以 text/event-stream 输出 start/message/ping/error/end 事件，客户端可实时接收模型回复。",
    tags=["Chat"],
    response_class=StreamingResponse,
    response_model=ChatStreamServerSentEvent,
    responses=CHAT_STREAM_RESPONSES,
)
async def chat_stream(request: ChatRequest):
    async def sse_generator():
        async def sse_event(event: str, data_model):
            return f"event: {event}\ndata: {data_model.model_dump_json(exclude_none=True)}\n\n"
        
        start_event = SSEStartEvent(
            status="connected",
            timestamp=datetime.now().isoformat(),
            thread_id=request.thread_id,
        )
        yield await sse_event("start", start_event)
        
        queue = asyncio.Queue()

        async def produce_messages():
            try:
                async with graph_session() as graph:
                    config = {"configurable": {"thread_id": request.thread_id}}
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
                            msg_event = SSEMessageEvent(
                                content=chunk.content,
                                timestamp=datetime.now().isoformat(),
                                thread_id=request.thread_id,
                            )
                            await queue.put(("message", msg_event))

                    end_event = SSEEndEvent(
                        status="completed",
                        timestamp=datetime.now().isoformat(),
                        thread_id=request.thread_id,
                    )
                    await queue.put(("end", end_event))
            except Exception as e:
                raw_message = str(e)
                lowered = raw_message.lower()
                if "temperature" in lowered:
                    friendly_message = (
                        "流式处理失败: temperature 参数设置错误，建议使用默认值"
                    )
                else:
                    friendly_message = f"流式处理失败: {raw_message}"

                error_event = SSEErrorEvent(
                    code=1004,
                    message=friendly_message,
                    timestamp=datetime.now().isoformat(),
                    thread_id=request.thread_id,
                )
                await queue.put(("error", error_event))

                error_end_event = SSEEndEvent(
                    status="error_completed",
                    timestamp=datetime.now().isoformat(),
                    thread_id=request.thread_id,
                )
                await queue.put(("end", error_end_event))

        producer = asyncio.create_task(produce_messages())
        try:
            while True:
                event_type, event_data = await queue.get()
                yield await sse_event(event_type, event_data)
                if event_type == "end":
                    break
        finally:
            if not producer.done():
                producer.cancel()
            await asyncio.gather(producer, return_exceptions=True)
    
    headers = {
        "Cache-Control": "no-cache",
        "Content-Type": "text/event-stream",
        "Connection": "keep-alive",
        "X-Accel-Buffering": "no",
        "Access-Control-Allow-Origin": "*",
        "Access-Control-Allow-Headers": "*",
        "Access-Control-Allow-Methods": "*",
    }
    return StreamingResponse(sse_generator(), media_type="text/event-stream", headers=headers)

__all__ = ["router"]
