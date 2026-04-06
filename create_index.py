import asyncio
from qdrant_client.models import PayloadSchemaType
from app.database import qdrant_client
from app.config import get_settings

async def main():
    settings = get_settings()
    await qdrant_client.create_payload_index(
        collection_name=settings.qdrant_collection,
        field_name="difficulty",
        field_schema=PayloadSchemaType.INTEGER,
    )
    await qdrant_client.create_payload_index(
        collection_name=settings.qdrant_collection,
        field_name="subject",
        field_schema=PayloadSchemaType.KEYWORD,
    )
    print("Created indices.")

if __name__ == "__main__":
    asyncio.run(main())
