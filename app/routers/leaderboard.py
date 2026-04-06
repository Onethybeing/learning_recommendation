from fastapi import APIRouter
from sqlalchemy import text
from app.database import engine, redis_client, get_cached, set_cached
from app.routers.analyze import analyze

router = APIRouter()

def compute_score(analysis: dict) -> float:
    accuracy_score = analysis.get("overall_accuracy", 0) / 100
    avg_speed = analysis.get("avg_speed", 180)
    speed_score = max(0, 1 - (avg_speed - 60) / 200)
    completion_score = 1 - analysis.get("abort_rate", 0)
    score = (accuracy_score * 0.6 + speed_score * 0.25 + completion_score * 0.15) * 100
    return round(score, 4)

@router.get("/leaderboard")
async def get_leaderboard():
    cache_key = "leaderboard"
    cached = await get_cached(redis_client, cache_key)
    if cached:
        cached["cached"] = True
        return cached

    async with engine.connect() as conn:
        res = await conn.execute(text("SELECT student_id FROM students"))
        students = [row[0] for row in res]

    leaderboard = []
    for sid in students:
        anal = await analyze(sid)
        if "analysis" in anal:
            a = anal["analysis"]
            score = compute_score(a)
            st_chap = a.get("strong_chapters", ["None"])[0] if a.get("strong_chapters") else "None"
            wk_chap = a.get("weak_chapters", ["None"])[0] if a.get("weak_chapters") else "None"
            leaderboard.append({
                "student_id": sid,
                "name": anal.get("name"),
                "score": score,
                "overall_accuracy": a.get("overall_accuracy"),
                "speed_label": a.get("speed_label"),
                "strongest_chapter": st_chap,
                "weakest_chapter": wk_chap
            })

    leaderboard.sort(key=lambda x: x["score"], reverse=True)
    for i, item in enumerate(leaderboard):
        item["rank"] = i + 1

    response = {
        "leaderboard": leaderboard,
        "cached": False
    }
    await set_cached(redis_client, cache_key, response, 300)
    return response

