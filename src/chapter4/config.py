"""
Chapter 4 配置管理模块

使用单例模式统一管理环境变量配置，避免重复加载。
"""
import os
from dotenv import load_dotenv
from typing import Optional


class Config:
    """
    配置管理类（单例模式）

    在模块首次导入时加载 .env 文件，后续访问直接返回缓存的配置值。

    Args:
        env_path: .env 文件的路径，如果为 None 则不加载（假设已通过其他方式加载）
    """
    _instance: Optional['Config'] = None
    _loaded = False

    def __new__(cls, env_path: Optional[str] = None):
        if cls._instance is None:
            cls._instance = super().__new__(cls)
        return cls._instance

    def __init__(self, env_path: Optional[str] = None):
        # 确保只加载一次 .env 文件
        if not Config._loaded:
            if env_path:
                load_dotenv(env_path)
            Config._loaded = True

    @property
    def api_key(self) -> str:
        """OpenAI 兼容 API Key"""
        return os.getenv("API_KEY")

    @property
    def base_url(self) -> str:
        """OpenAI 兼容 Base URL"""
        return os.getenv("BASE_URL")

    @property
    def model_id(self) -> str:
        """模型 ID"""
        return os.getenv("MODEL_ID")

    @property
    def serper_api_key(self) -> str:
        """Serper Search API Key"""
        return os.getenv("SERPER_API_KEY")

    @property
    def llm_timeout(self) -> int:
        """LLM 请求超时时间（秒）"""
        return int(os.getenv("LLM_TIMEOUT", 60))

    def get(self, key: str, default=None):
        """
        获取任意环境变量

        Args:
            key: 环境变量名
            default: 默认值

        Returns:
            环境变量值或默认值
        """
        return os.getenv(key, default)


# 全局配置实例（单例）
env_path = "/home/hkl/hello-agents/.env"
config = Config(env_path)
