"""统一配置管理模块"""

from functools import lru_cache
from pathlib import Path

from pydantic import BaseModel, ConfigDict, Field


class BaseConfigModel(BaseModel):
    """提供可变赋值的基础配置模型"""

    model_config = ConfigDict(validate_assignment=True)


class LLMConfig(BaseConfigModel):
    """LLM 模型配置"""
    
    model: str = Field(default="deepseek-chat", description="模型名称")
    base_url: str = Field(default="https://api.deepseek.com/v1", description="API 基础 URL")
    api_key: str = Field(default="", description="API 密钥")
    temperature: float | None = Field(default=None, description="温度参数")
    max_tokens: int = Field(default=1024, ge=1, description="最大生成 token 数")
    
class DatabaseConfig(BaseConfigModel):
    """数据库配置"""
    
    path: str = Field(default="configs/checkpoints.db", description="数据库文件路径")
    timeout: float = Field(default=30.0, ge=1.0, description="连接超时时间(秒)")
    
    @property
    def full_path(self) -> Path:
        """返回数据库文件的完整路径"""
        return Path(self.path).resolve()
    
    @property
    def conn_string(self) -> str:
        """返回数据库连接字符串"""
        return str(self.full_path)


class APIConfig(BaseConfigModel):
    """API 服务配置"""
    
    host: str = Field(default="127.0.0.1", description="服务监听地址")
    port: int = Field(default=30701, ge=1, le=65535, description="服务监听端口")
    base_url: str = Field(default="http://127.0.0.1:30701", description="API 基础 URL")
    
class SummaryConfig(BaseConfigModel):
    """摘要功能配置"""
    
    message_threshold: int = Field(default=18, ge=4, description="触发摘要的消息数量阈值")
    token_threshold: int = Field(default=4096, ge=100, description="触发摘要的 token 数量阈值")
    keep_recent_messages: int = Field(default=8, ge=2, description="摘要后保留的最近消息数")
    
class AppConfig(BaseConfigModel):
    """应用程序主配置"""
    
    llm: LLMConfig = Field(default_factory=LLMConfig)
    database: DatabaseConfig = Field(default_factory=DatabaseConfig)
    api: APIConfig = Field(default_factory=APIConfig)
    summary: SummaryConfig = Field(default_factory=SummaryConfig)
    
    def ensure_directories(self) -> None:
        """确保必要的目录存在"""
        db_dir = self.database.full_path.parent
        db_dir.mkdir(parents=True, exist_ok=True)


@lru_cache
def get_config() -> AppConfig:
    """获取全局配置实例(单例模式)"""
    config = AppConfig()
    config.ensure_directories()
    return config


# 导出便捷函数
def get_llm_config() -> LLMConfig:
    """获取 LLM 配置"""
    return get_config().llm


def get_db_config() -> DatabaseConfig:
    """获取数据库配置"""
    return get_config().database


def get_api_config() -> APIConfig:
    """获取 API 配置"""
    return get_config().api


def get_summary_config() -> SummaryConfig:
    """获取摘要配置"""
    return get_config().summary


__all__ = [
    "AppConfig",
    "LLMConfig",
    "DatabaseConfig",
    "APIConfig",
    "SummaryConfig",
    "get_config",
    "get_llm_config",
    "get_db_config",
    "get_api_config",
    "get_summary_config",
]
