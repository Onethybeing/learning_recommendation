from pydantic_settings import BaseSettings
from functools import lru_cache

class Settings(BaseSettings):
    groq_api_key: str
    qdrant_url: str
    qdrant_api_key: str
    neon_database_url: str
    redis_url: str
    qdrant_collection: str = "acadza_questions"

    class Config:
        env_file = ".env"

@lru_cache
def get_settings():
    return Settings()
