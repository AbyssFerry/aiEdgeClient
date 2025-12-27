"""运行期配置相关 API"""

from datetime import datetime, timezone
from fastapi import APIRouter, HTTPException

from api.models.config import (
    LLMInitRequest,
    LLMInitResponse,
)
from api.models.response import ApiResponse, success_response
from api.dependencies import ModelRegistry
from core.config import get_llm_config
from core.graph import load_model
from core.tools import tools

router = APIRouter(tags=["System"])

_models_initialized = False


@router.post(
    "/llm/init",
    summary="通过 API Key 初始化或重置模型",
    description="按需在运行期注入 LLM API Key, 并初始化所有路由使用的模型实例。",
    response_model=ApiResponse[LLMInitResponse],
)
async def initialize_llm(request: LLMInitRequest) -> ApiResponse[LLMInitResponse]:
    global _models_initialized  # pylint: disable=global-statement

    api_key = request.api_key.strip()
    model_name = request.model.strip()
    base_url = request.base_url.strip()
    temperature = request.temperature
    if not api_key or not model_name or not base_url:
        raise HTTPException(status_code=400, detail="模型、基础 URL 和 API Key 均不能为空")

    config = get_llm_config()
    config.model = model_name
    config.base_url = base_url
    config.api_key = api_key
    config.temperature = temperature

    try:
        base_model = load_model(api_key=api_key)
    except ValueError as exc:  # load_model 自身的输入校验
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    except Exception as exc:  # pylint: disable=broad-except
        raise HTTPException(status_code=500, detail=f"初始化模型失败: {exc}") from exc

    model_with_tools = base_model.bind_tools(tools)
    ModelRegistry.set_models(base_model, model_with_tools)

    response = LLMInitResponse(
        model_name=get_llm_config().model,
        initialized_at=datetime.now(timezone.utc),
        reinitialized=_models_initialized,
    )
    _models_initialized = True
    return success_response(response)


__all__ = ["router"]
