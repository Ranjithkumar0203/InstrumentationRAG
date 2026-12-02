from functools import lru_cache
from pathlib import Path
from pydantic_settings import BaseSettings, SettingsConfigDict

class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file='.env', extra='ignore')
    database_url: str = 'postgresql+psycopg://postgres:postgres@localhost:5432/instrumentation'
    redis_url: str = 'redis://localhost:6379/0'
    groq_api_key: str = ''
    llm_model: str = 'groq/llama-3.3-70b-versatile'
    embedding_model: str = 'sentence-transformers/all-MiniLM-L6-v2'
    embedding_dim: int = 384
    data_dir: Path = Path('data')
    cors_origins: str = 'http://localhost:5173'
    max_upload_mb: int = 20
    retrieval_limit: int = 6
    retrieval_threshold: float = 0.45
    langfuse_public_key: str = ''
    langfuse_secret_key: str = ''
    langfuse_base_url: str = 'https://cloud.langfuse.com'

@lru_cache
def get_settings() -> Settings:
    return Settings()
