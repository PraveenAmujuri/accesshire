"""
End-to-End Dataset Collection & MongoDB Atlas RAG Ingestion Script
1. Collects authentic human-authored Q&A from 10 Stack Exchange communities.
2. Normalizes & stores raw backups + processed `rag_corpus` JSONs.
3. Generates 768-dim Gemini embeddings (`gemini-embedding-001`) in batches.
4. Upserts idempotently into MongoDB Atlas `accesshire_db.interview_questions`.
"""

import asyncio
import logging
import os
import sys
from collections import Counter

backend_dir = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
if backend_dir not in sys.path:
    sys.path.insert(0, backend_dir)

from app.core.database import close_mongo_connection, connect_to_mongo, db_instance
from app.services.rag_ingestion_service import COLLECTION_NAME, RAGIngestionService
from app.services.stackexchange_collector import StackExchangeCollector

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
)
logger = logging.getLogger("accesshire.collect_and_ingest")


async def main_async() -> int:
    print("=" * 70)
    print("AccessHire AI - Authentic Dataset Collection & Atlas Ingestion")
    print("=" * 70)

    # Step 1: Collect Stack Exchange datasets
    collector = StackExchangeCollector()
    se_results = collector.collect_all()

    print("\nStack Exchange Collection Summary:")
    for r in se_results:
        print(
            f"  * {r['dataset']}: raw={r['raw_count']}, "
            f"processed={r['processed_count']}, removed={r['removed']}"
        )

    # Step 2: Connect to MongoDB Atlas and run idempotent ingestion
    await connect_to_mongo()
    try:
        if db_instance.db is None:
            logger.error("MongoDB Atlas connection unavailable.")
            return 1

        service = RAGIngestionService(db=db_instance.db)
        summary = await service.ingest(dry_run=False)

        col = db_instance.db[COLLECTION_NAME]
        total_docs = await col.count_documents({})

        # Aggregate counts by dataset
        dataset_counts = Counter()
        role_counts = Counter()
        async for doc in col.find({}, {"source_dataset": 1, "extra_metadata.job_roles": 1}):
            dataset_counts[doc.get("source_dataset", "Unknown")] += 1
            for role in (doc.get("extra_metadata") or {}).get("job_roles", []):
                role_counts[role] += 1

        print("\n" + "=" * 70)
        print("MongoDB Atlas Ingestion Summary")
        print("=" * 70)
        print(f"Embedding Model:      {summary['embedding_model']} ({summary['embedding_dimensions']}d)")
        print(f"Eligible RAG Records: {summary['total_eligible']}")
        print(f"Imported (New):       {summary['imported']}")
        print(f"Updated:              {summary['updated']}")
        print(f"Skipped (Unchanged):  {summary['skipped']}")
        print(f"Failed:               {summary['failed']}")
        print(f"Final Atlas Count:    {total_docs} documents in `accesshire_db.{COLLECTION_NAME}`")
        print("-" * 70)
        print("Documents by Dataset:")
        for ds, cnt in dataset_counts.most_common():
            print(f"  - {ds}: {cnt}")
        print("Documents by Job Role Tag:")
        for role, cnt in role_counts.most_common():
            print(f"  - {role}: {cnt}")
        print("=" * 70)
        return 0 if summary["failed"] == 0 else 1
    finally:
        await close_mongo_connection()


if __name__ == "__main__":
    sys.exit(asyncio.run(main_async()))
