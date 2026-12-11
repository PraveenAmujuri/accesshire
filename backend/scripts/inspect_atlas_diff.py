import asyncio
import os
import sys

backend_dir = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
if backend_dir not in sys.path:
    sys.path.insert(0, backend_dir)

from app.core.database import close_mongo_connection, connect_to_mongo, db_instance
from app.services.rag_ingestion_service import COLLECTION_NAME, RAGIngestionService


async def inspect_diff():
    await connect_to_mongo()
    try:
        service = RAGIngestionService(db=db_instance.db)
        eligible_records, _ = service.load_rag_records()
        eligible_ids = {r.question_id for r in eligible_records}

        col = db_instance.db[COLLECTION_NAME]
        total_atlas = await col.count_documents({})
        not_in_eligible = []
        async for doc in col.find(
            {},
            {"question_id": 1, "source_dataset": 1, "source_reference": 1, "question": 1},
        ):
            if doc["question_id"] not in eligible_ids:
                not_in_eligible.append(doc)

        print(f"Total Atlas docs: {total_atlas}")
        print(f"Eligible local records: {len(eligible_ids)}")
        print(f"Matched (unchanged): {total_atlas - len(not_in_eligible)}")
        print(f"In Atlas but not in eligible processed/: {len(not_in_eligible)}")
        for d in not_in_eligible[:25]:
            q_preview = (d.get("question") or "")[:70].replace("\n", " ")
            print(
                f"  - {d['question_id']} | {d.get('source_dataset')} | "
                f"{d.get('source_reference')} | {q_preview}..."
            )
    finally:
        await close_mongo_connection()


if __name__ == "__main__":
    asyncio.run(inspect_diff())
