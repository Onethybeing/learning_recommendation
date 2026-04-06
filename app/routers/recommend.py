from fastapi import APIRouter, HTTPException
from sqlalchemy import text
from app.database import engine, redis_client, qdrant_client, get_cached, set_cached
from app.routers.analyze import analyze
from app.recommendation.rules import get_dost_steps
from app.recommendation.retriever import retrieve_questions
from app.llm.groq_client import generate_step_message

router = APIRouter()

@router.post("/recommend/{student_id}")
async def recommend(student_id: str):
    cache_key = f"recommend:{student_id}"
    cached = await get_cached(redis_client, cache_key)
    if cached:
        cached["cached"] = True
        return cached

    # Call analysis
    analysis_res = await analyze(student_id)
    if "analysis" not in analysis_res:
        return analysis_res # Error or no sessions

    analysis = analysis_res["analysis"]
    student_name = analysis_res["name"]

    steps = get_dost_steps(analysis)

    for i, step in enumerate(steps):
        # Retrieve questions
        q_ids = await retrieve_questions(
            qdrant_client,
            step.get("target_subject", "Physics"),
            step["target_chapter"],
            step["dost_type"],
            n=5
        )
        step["question_ids"] = q_ids

        # Generate message
        message = await generate_step_message(
            student_name,
            step["dost_type"],
            step["target_chapter"],
            step["reasoning"]
        )
        step["message"] = message

    response = {
        "student_id": student_id,
        "name": student_name,
        "steps": steps,
        "cached": False
    }

    await set_cached(redis_client, cache_key, response, 1800)
    return response

