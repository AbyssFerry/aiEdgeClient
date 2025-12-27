"""FastAPI 应用实例"""

from contextlib import asynccontextmanager
from fastapi import FastAPI
from api.dependencies import ModelRegistry
from api.routes.chat import router as chat_router
from api.routes.chat_stream import router as chat_stream_router
from api.routes.summary import router as summary_router
from api.routes.threads import router as threads_router
from api.routes.history import router as history_router
from api.routes.health import router as health_router
from api.routes.config import router as config_router

@asynccontextmanager
async def lifespan(app: FastAPI):
    """应用生命周期管理"""
    yield
    
    # 关闭时清理资源
    ModelRegistry.clear()


def create_app() -> FastAPI:
    """创建并配置 FastAPI 应用实例"""
    app = FastAPI(title="LLM Chat API", description="基于大型语言模型的聊天 API 服务", lifespan=lifespan)
    
    # 注册所有路由
    app.include_router(chat_router)
    app.include_router(chat_stream_router)
    app.include_router(summary_router)
    app.include_router(config_router)
    app.include_router(threads_router)
    app.include_router(history_router)
    app.include_router(health_router)
    
    return app


# 导出应用实例
app = create_app()

__all__ = ["app", "create_app"]
