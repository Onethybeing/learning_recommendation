from fastapi import APIRouter, HTTPException
from sqlalchemy import text
from app.database import engine, redis_client, get_cached, set_cached
from app.analysis.engine import analyze_student

router = APIRouter()

@router.post("/analyze/{student_id}")
async def analyze(student_id: str):
    cache_key = f"analyze:{student_id}"
    cached = await get_cached(redis_client, cache_key)
    if cached:
        cached["cached"] = True
        return cached

    async with engine.connect() as conn:
        result = await conn.execute(
            text("SELECT name FROM students WHERE student_id = :sid"), 
            {"sid": student_id}
        )
        row = result.first()
        if not row:
            raise HTTPException(status_code=404, detail="Student not found")
        student_name = row[0]

        attempts_res = await conn.execute(
            text("SELECT * FROM attempts WHERE student_id = :sid ORDER BY date ASC"),
            {"sid": student_id}
        )
        attempts = [dict(r._mapping) for r in attempts_res]

    if not attempts:
        return {"student_id": student_id, "name": student_name, "message": "No sessions found."}
        
    analysis = analyze_student(attempts)
    
    response = {
        "student_id": student_id,
        "name": student_name,
        "analysis": analysis,
        "insights": [], # Add insights based on analysis (optional)
        "cached": False
    }
    
    await set_cached(redis_client, cache_key, response, 3600)
    return response

