from fastapi import APIRouter, HTTPException
from app.database import qdrant_client, get_settings
from qdrant_client.models import Filter, FieldCondition, MatchValue

router = APIRouter()

@router.get("/question/{question_id}")
async def get_question(question_id: str):
    settings = get_settings()
    results = await qdrant_client.query_points(
        collection_name=settings.qdrant_collection,
        query=[0] * 384, # Dummy vector
        query_filter=Filter(must=[
            FieldCondition(key="qid", match=MatchValue(value=question_id))
        ]),
        limit=1
    )
    if not results.points:
        raise HTTPException(status_code=404, detail="Question not found")
        
    p = results.points[0].payload
    return {
        "qid": p["qid"],
        "subject": p.get("subject"),
        "topic": p.get("topic"),
        "subtopic": p.get("subtopic"),
        "difficulty": p.get("difficulty"),
        "questionType": p.get("questionType"),
        "question_preview": p.get("question_text", "")[:200]
    }
