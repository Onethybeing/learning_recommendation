import json
import logging
import re
from datetime import datetime
from sqlalchemy import text
from app.database import engine, qdrant_client, get_settings
from app.ingestion.cleaner import normalize_marks, normalize_id
from sentence_transformers import SentenceTransformer
from qdrant_client.models import Distance, VectorParams, PointStruct

logger = logging.getLogger(__name__)

async def load_all_data():
    settings = get_settings()

    async with engine.begin() as conn:
        result = await conn.execute(text("SELECT COUNT(*) FROM students"))
        count = result.scalar()
        if count > 0:
            logger.info(f"Database already seeded with {count} students. Skipping insertion.")
        else:
            with open("data/student_performance.json", "r", encoding="utf-8") as f:
                students_data = json.load(f)
            
            inserted_students = 0
            for student in students_data:
                await conn.execute(text("""
                    INSERT INTO students (student_id, name, class, stream)
                    VALUES (:id, :name, :cls, :stream)
                    ON CONFLICT (student_id) DO NOTHING
                """), {
                    "id": student["student_id"],
                    "name": student.get("name"),
                    "cls": student.get("class"),
                    "stream": student.get("stream")
                })
                
                for att in student.get("attempts", []):
                    marks_dict = normalize_marks(att.get("marks"))
                    await conn.execute(text("""
                        INSERT INTO attempts (
                            attempt_id, student_id, date, mode, exam_pattern, subject, chapters,
                            duration_minutes, time_taken_minutes, completed, total_questions, attempted,
                            skipped, marks_raw, marks_obtained, total_marks, percentage,
                            avg_time_per_q_seconds, slowest_question_id, fastest_question_id
                        ) VALUES (
                            :aid, :sid, :date, :mode, :pattern, :sub, :chaps,
                            :dur, :taken, :comp, :total_q, :att_q, :skip, :raw_marks,
                            :obt, :total_m, :pct, :avg_time, :slow, :fast
                        ) ON CONFLICT (attempt_id) DO NOTHING
                    """), {
                        "aid": att["attempt_id"],
                        "sid": student["student_id"],
                        "date": datetime.strptime(att["date"], "%Y-%m-%d").date() if att.get("date") else None,
                        "mode": att.get("mode"),
                        "pattern": att.get("exam_pattern"),
                        "sub": att.get("subject"),
                        "chaps": att.get("chapters", []),
                        "dur": att.get("duration_minutes"),
                        "taken": att.get("time_taken_minutes"),
                        "comp": att.get("completed"),
                        "total_q": att.get("total_questions"),
                        "att_q": att.get("attempted"),
                        "skip": att.get("skipped"),
                        "raw_marks": str(att.get("marks")) if att.get("marks") is not None else None,
                        "obt": marks_dict.get("marks_obtained"),
                        "total_m": marks_dict.get("total_marks"),
                        "pct": marks_dict.get("percentage"),
                        "avg_time": att.get("avg_time_per_question_seconds"),
                        "slow": att.get("slowest_question_id"),
                        "fast": att.get("fastest_question_id")
                    })
                inserted_students += 1
            logger.info(f"Loaded {inserted_students} students.")

    if not qdrant_client:
        logger.error("Qdrant client not initialized. Skipping embedding load.")
        return

    try:
        if await qdrant_client.collection_exists(settings.qdrant_collection):
            col_info = await qdrant_client.get_collection(settings.qdrant_collection)
            if col_info.points_count > 0:
                logger.info(f"Qdrant collection '{settings.qdrant_collection}' already has {col_info.points_count} points. Skipping load.")
                return
        else:
            await qdrant_client.create_collection(
                collection_name=settings.qdrant_collection,
                vectors_config=VectorParams(size=384, distance=Distance.COSINE),
            )
    except Exception as e:
        logger.error(f"Error checking Qdrant collection: {e}")

    try:
        with open("data/question_bank.json", "r", encoding="utf-8") as f:
            questions = json.load(f)
            
        model = SentenceTransformer("all-MiniLM-L6-v2")
        points = []
        skipped_count = 0
        seen_qids = set()

        for q in questions:
            if not q.get("difficulty"):
                skipped_count += 1
                continue
            
            q_type = q.get("questionType", "")
            if q_type in ["scq", "mcq"]:
                q_details = q.get(q_type, {})
                if not q_details.get("answer"):
                    skipped_count += 1
                    continue
                html_text = q_details.get("question", "")
            elif q_type == "integerQuestion":
                q_details = q.get(q_type, {})
                if q_details.get("answer") is None:
                    skipped_count += 1
                    continue
                html_text = q_details.get("question", "")
            else:
                html_text = str(q.get("question", ""))
            
            clean_id = normalize_id(q.get("_id"))
            qid = q.get("qid")
            if not qid:
                qid = clean_id
                
            if qid in seen_qids:
                skipped_count += 1
                continue
            seen_qids.add(qid)
            
            clean_text = re.sub(r'<[^>]+>', '', html_text).strip()
            
            payload = {
                "qid": qid,
                "subject": q.get("subject"),
                "topic": q.get("topic"),
                "subtopic": q.get("subtopic"),
                "difficulty": q.get("difficulty"),
                "questionType": q_type,
                "question_text": clean_text
            }
            
            vector = model.encode(clean_text).tolist()
            
            point_id = hash(qid) & ((1<<63)-1) # Create int id from string
            # Check if qdrant takes string uuids or ints; async uses ints or uuids
            import uuid
            point_uuid = str(uuid.uuid5(uuid.NAMESPACE_OID, qid))

            points.append(
                PointStruct(
                    id=point_uuid,
                    vector=vector,
                    payload=payload
                )
            )

        if points:
            # Upsert in batches of 100
            batch_size = 100
            for i in range(0, len(points), batch_size):
                await qdrant_client.upsert(
                    collection_name=settings.qdrant_collection,
                    points=points[i:i+batch_size]
                )
        logger.info(f"Loaded {len(points)} questions into Qdrant. Skipped {skipped_count} bad rows.")
    except Exception as e:
        logger.error(f"Error loading to Qdrant: {e}")
