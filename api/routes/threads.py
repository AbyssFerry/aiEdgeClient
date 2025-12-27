from fastapi import APIRouter
from langgraph.checkpoint.sqlite.aio import AsyncSqliteSaver
from core.config import get_db_config
from api.models.thread import ThreadListResponse, ThreadInfo
from api.models.response import ApiResponse, success_response

router = APIRouter()

@router.get(
    "/threads",
    summary="列出所有会话线程",
    description="查询 checkpoint 数据库，按最新 checkpoint 排序返回所有线程列表。",
    tags=["Threads"],
    response_model=ApiResponse[ThreadListResponse],
)
async def list_threads() -> ApiResponse[ThreadListResponse]:
    db_config = get_db_config()
    async with AsyncSqliteSaver.from_conn_string(db_config.conn_string) as checkpointer:
        await checkpointer.setup()
        query = (
            "SELECT thread_id, MAX(checkpoint_id) as last_checkpoint_id "
            "FROM checkpoints GROUP BY thread_id ORDER BY last_checkpoint_id DESC"
        )
        async with checkpointer.conn.execute(query) as cursor:
            rows = await cursor.fetchall()
    threads = [ThreadInfo(thread_id=row[0], last_checkpoint_id=row[1]) for row in rows]
    return success_response(ThreadListResponse(threads=threads))

__all__ = ["router"]
