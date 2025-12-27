"""Shared runtime dependencies for API routers."""

from __future__ import annotations

from contextlib import asynccontextmanager
from typing import Any, AsyncIterator, Tuple

from fastapi import HTTPException
from langgraph.checkpoint.sqlite.aio import AsyncSqliteSaver

from core.config import get_db_config
from core.graph import build_graph


class ModelRegistry:
    """Central store for lazily injected LLM instances."""

    _base_model: Any | None = None
    _model_with_tools: Any | None = None

    @classmethod
    def set_models(cls, base_model: Any, model_with_tools: Any) -> None:
        cls._base_model = base_model
        cls._model_with_tools = model_with_tools

    @classmethod
    def clear(cls) -> None:
        cls._base_model = None
        cls._model_with_tools = None

    @classmethod
    def require_models(cls) -> Tuple[Any, Any]:
        if not cls._base_model or not cls._model_with_tools:
            raise HTTPException(status_code=500, detail="模型未初始化")
        return cls._base_model, cls._model_with_tools


@asynccontextmanager
async def graph_session() -> AsyncIterator[Any]:
    """Provide a compiled graph guarded by checkpoint lifecycle."""
    base_model, model_with_tools = ModelRegistry.require_models()
    db_config = get_db_config()
    async with AsyncSqliteSaver.from_conn_string(db_config.conn_string) as checkpointer:
        graph = await build_graph(model_with_tools, base_model, checkpointer)
        yield graph


__all__ = ["ModelRegistry", "graph_session"]
