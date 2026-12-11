"""
CLI Command to Import Processed RAG Questions into MongoDB Atlas.
Generates Gemini embeddings and performs idempotent upserts into `interview_questions`.
Never runs automatically during FastAPI startup.
"""

import argparse
import asyncio
import logging
import os
import sys

# Ensure backend directory is in sys.path when executed directly
backend_dir = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
if backend_dir not in sys.path:
    sys.path.insert(0, backend_dir)

from app.core.database import close_mongo_connection, connect_to_mongo, db_instance
from app.services.rag_ingestion_service import RAGIngestionService

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
)
logger = logging.getLogger("accesshire.import_rag_cli")


async def run_import(dry_run: bool = False) -> int:
    await connect_to_mongo()
    try:
        if db_instance.db is None and not dry_run:
            logger.error("Cannot run ingestion: MongoDB connection is unavailable.")
            return 1

        service = RAGIngestionService(db=db_instance.db)
        summary = await service.ingest(dry_run=dry_run)

        print("=" * 70)
        print("AccessHire AI - MongoDB Atlas RAG Ingestion Summary")
        print("=" * 70)
        print(f"Mode:                 {'DRY RUN' if summary['dry_run'] else 'LIVE IMPORT'}")
        print(f"Embedding Model:      {summary['embedding_model']}")
        print(f"Embedding Dimensions: {summary['embedding_dimensions']}")
        print(f"Eligible RAG Records: {summary['total_eligible']}")
        print(f"Excluded Non-RAG:     {summary['excluded_non_rag']}")
        print("-" * 70)
        print(f"Imported (New):       {summary['imported']}")
        print(f"Updated (Re-embedded):{summary['updated']}")
        print(f"Skipped (Unchanged):  {summary['skipped']}")
        print(f"Failed:               {summary['failed']}")
        print("=" * 70)
        return 0 if summary["failed"] == 0 else 1
    finally:
        await close_mongo_connection()


def main():
    parser = argparse.ArgumentParser(
        description="Import processed RAG datasets into MongoDB Atlas `interview_questions`."
    )
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="Validate records and compute diff without calling Gemini or writing to MongoDB.",
    )
    args = parser.parse_args()
    exit_code = asyncio.run(run_import(dry_run=args.dry_run))
    sys.exit(exit_code)


if __name__ == "__main__":
    main()
