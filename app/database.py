import json
import logging
from contextlib import asynccontextmanager
from sqlalchemy.ext.asyncio import create_async_engine
from qdrant_client import AsyncQdrantClient
from qdrant_client.http import models as rest
from redis.asyncio import Redis
from app.config import get_settings

logger = logging.getLogger(__name__)
settings = get_settings()

engine = create_async_engine(settings.neon_database_url, echo=False)

# Using Dummy Redis client to bypass Semaphore blocking during demo testing
class DummyRedis:
    async def get(self, key): return None
    async def setex(self, key, ttl, val): pass
    async def close(self): pass

redis_client = DummyRedis()
logger.info("Using Dummy Redis to prevent upstream timeouts")

try:
    qdrant_client = AsyncQdrantClient(
        url=settings.qdrant_url,
        api_key=settings.qdrant_api_key,
        timeout=10.0
    )
except Exception as e:
    qdrant_client = None
    logger.error(f"Error connecting to Qdrant: {e}")

async def init_db():
    async with engine.begin() as conn:
        from sqlalchemy import text
        await conn.execute(text("""
        CREATE TABLE IF NOT EXISTS students (
            student_id TEXT PRIMARY KEY,
            name TEXT,
            class INTEGER,
            stream TEXT,
            created_at TIMESTAMPTZ DEFAULT NOW()
        );
        """))
        await conn.execute(text("""
        CREATE TABLE IF NOT EXISTS attempts (
            attempt_id TEXT PRIMARY KEY,
            student_id TEXT REFERENCES students(student_id),
            date DATE,
            mode TEXT,
            exam_pattern TEXT,
            subject TEXT,
            chapters TEXT[],
            duration_minutes INTEGER,
            time_taken_minutes INTEGER,
            completed BOOLEAN,
            total_questions INTEGER,
            attempted INTEGER,
            skipped INTEGER,
            marks_raw TEXT,
            marks_obtained FLOAT,
            total_marks FLOAT,
            percentage FLOAT,
            avg_time_per_q_seconds INTEGER,
            slowest_question_id TEXT,
            fastest_question_id TEXT
        );
        """))
        await conn.execute(text("""
        CREATE TABLE IF NOT EXISTS analysis_cache (
            student_id TEXT PRIMARY KEY,
            result JSONB,
            computed_at TIMESTAMPTZ DEFAULT NOW()
        );
        """))

async def close_db():
    await engine.dispose()
    if redis_client:
        await redis_client.close()
    if qdrant_client:
        await qdrant_client.close()

async def get_cached(redis, key: str):
    if not redis: return None
    try:
        val = await redis.get(key)
        return json.loads(val) if val else None
    except:
        return None

async def set_cached(redis, key: str, data: dict, ttl: int):
    if not redis: return
    try:
        await redis.setex(key, ttl, json.dumps(data))
    except:
        pass
