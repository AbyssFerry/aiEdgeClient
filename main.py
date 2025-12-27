"""FastAPI 聊天服务启动入口"""

import os
import sys

from core.config import get_api_config
from api.app import app


def _ensure_stream(stream_name: str) -> None:
    """Make sure sys.stdout/sys.stderr exist for uvicorn's logging setup."""

    stream = getattr(sys, stream_name, None)
    if stream is not None:
        return

    devnull = open(os.devnull, "w", encoding="utf-8")
    setattr(sys, stream_name, devnull)


for _name in ("stdout", "stderr"):
    _ensure_stream(_name)


if __name__ == "__main__":
    import uvicorn
    api_config = get_api_config()
    uvicorn.run(app, host=api_config.host, port=api_config.port)