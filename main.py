from fastapi import FastAPI
from contextlib import asynccontextmanager
from app.database import init_db, close_db
from app.ingestion.loader import load_all_data
from app.routers import analyze, recommend, question, leaderboard
import logging

logging.basicConfig(level=logging.INFO)

@asynccontextmanager
async def lifespan(app: FastAPI):
    logging.info("Starting up...")
    await init_db()
    logging.info("DB initialized.")
    await load_all_data()
    logging.info("Data loaded.")
    yield
    logging.info("Shutting down...")
    await close_db()

app = FastAPI(title="Acadza Adaptive Learning Planner", lifespan=lifespan)

app.include_router(analyze.router)
app.include_router(recommend.router)
app.include_router(question.router)
app.include_router(leaderboard.router)
