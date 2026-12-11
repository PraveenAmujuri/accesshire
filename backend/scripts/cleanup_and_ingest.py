"""
Cleanup 20 excluded ML/DS records (with local audit backup) and resume live RAG ingestion.
"""

import asyncio
import json
import logging
import math
import os
import sys
from collections import Counter

backend_dir = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
if backend_dir not in sys.path:
    sys.path.insert(0, backend_dir)

from app.core.database import close_mongo_connection, connect_to_mongo, db_instance
from app.services.rag_ingestion_service import COLLECTION_NAME, RAGIngestionService

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
)
logger = logging.getLogger("accesshire.cleanup_and_ingest")

TARGET_IDS = [f"ml_interview_bank_{i}" for i in range(1, 21)]
BACKUP_PATH = os.path.join(
    backend_dir, "data", "datasets", "metadata", "excluded_ml_interview_bank_backup.json"
)


async def main_async() -> int:
    await connect_to_mongo()
    try:
        col = db_instance.db[COLLECTION_NAME]

        # Step 1: Backup & delete only the 20 verified invalid records
        to_delete = []
        async for doc in col.find({"question_id": {"$in": TARGET_IDS}}):
            doc.pop("_id", None)
            to_delete.append(doc)

        if to_delete:
            os.makedirs(os.path.dirname(BACKUP_PATH), exist_ok=True)
            with open(BACKUP_PATH, "w", encoding="utf-8") as f:
                json.dump(to_delete, f, indent=2, ensure_ascii=False)
            res = await col.delete_many(
                {
                    "question_id": {"$in": TARGET_IDS},
                    "source_dataset": "ML & DS Coding Interview Question Bank",
                }
            )
            logger.info(
                "Backed up %d records to %s and deleted %d records from Atlas.",
                len(to_delete),
                BACKUP_PATH,
                res.deleted_count,
            )
        else:
            logger.info("No target ml_interview_bank_* records found in Atlas; skipping delete.")

        # Step 2: Resume live ingestion
        service = RAGIngestionService(db=db_instance.db)
        summary = await service.ingest(dry_run=False)

        # Step 3: Verify final state
        total_docs = await col.count_documents({})
        valid_768 = 0
        invalid_768 = 0
        ds_counts = Counter()
        ml_remaining = 0

        async for doc in col.find({}, {"question_id": 1, "source_dataset": 1, "embedding": 1}):
            if doc.get("question_id", "").startswith("ml_interview_bank_"):
                ml_remaining += 1
            ds_counts[doc.get("source_dataset", "Unknown")] += 1
            vec = doc.get("embedding")
            if (
                isinstance(vec, list)
                and len(vec) == 768
                and all(
                    isinstance(v, (int, float)) and not isinstance(v, bool) and math.isfinite(v)
                    for v in vec
                )
            ):
                valid_768 += 1
            else:
                invalid_768 += 1

        print("\n" + "=" * 70)
        print("AccessHire AI - Live RAG Ingestion & Verification Report")
        print("=" * 70)
        print(f"Eligible RAG Records:     {summary['total_eligible']}")
        print(f"Imported (New):           {summary['imported']}")
        print(f"Updated:                  {summary['updated']}")
        print(f"Skipped (Unchanged):      {summary['skipped']}")
        print(f"Failed (Quota/Batch):     {summary['failed']}")
        print("-" * 70)
        print(f"Final Atlas Doc Count:    {total_docs}")
        print(f"Valid 768-dim Embeddings: {valid_768}")
        print(f"Invalid Embeddings:       {invalid_768}")
        print(f"Remaining ml_interview_bank_*: {ml_remaining}")
        print("-" * 70)
        print("Dataset-wise Counts in Atlas:")
        for ds, cnt in ds_counts.most_common():
            print(f"  - {ds}: {cnt}")
        print("=" * 70)
        return 0 if summary["failed"] == 0 else 1
    finally:
        await close_mongo_connection()


if __name__ == "__main__":
    sys.exit(asyncio.run(main_async()))
