from sentence_transformers import SentenceTransformer
from qdrant_client import AsyncQdrantClient
from app.config import get_settings

model = SentenceTransformer("all-MiniLM-L6-v2")

async def retrieve_questions(
    qdrant_client: AsyncQdrantClient,
    subject: str,
    chapter: str,
    dost_type: str,
    n: int = 10
) -> list[str]:
    settings = get_settings()
    query_text = f"{chapter} {dost_type} {subject}"
    vector = model.encode(query_text).tolist()
    
    results = await qdrant_client.query_points(
        collection_name=settings.qdrant_collection,
        query=vector,
        limit=n
    )
    return [r.payload["qid"] for r in results.points]
