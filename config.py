import os
from dotenv import load_dotenv

class Config:
    def __init__(self):
        # 加载环境变量
        load_dotenv()
        
        # 模型配置
        self.model_name = os.getenv("MODEL_NAME", "gemma-3-1b-it-f16")
        self.api_host = os.getenv("API_HOST", "localhost")
        self.api_port = os.getenv("API_PORT", "23058")
        self.api_key = os.getenv("API_KEY", "not-needed")
        self.temperature = float(os.getenv("TEMPERATURE", "0.7"))
    
    @property
    def base_url(self):
        return f"http://{self.api_host}:{self.api_port}/v1"

config = Config()
