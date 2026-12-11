"""
Live Read-Only Verification for Phase 8B:
Tests actual MongoDB Atlas `$vectorSearch` (`interview_questions_vector_idx`),
metadata filtering, asked-question exclusion, and QuestionGenerationAgent integration.
Does not modify or delete any Atlas documents.
"""

import asyncio
import os
import sys

backend_dir = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
if backend_dir not in sys.path:
    sys.path.insert(0, backend_dir)

from app.core.database import close_mongo_connection, connect_to_mongo, db_instance
from app.core.orchestrator import orchestrator
from app.schemas.policy import PolicyDecision
from app.services.rag_retrieval_service import RAGRetrievalService
from app.services.state_engine import InterviewStateEngine


async def main():
    await connect_to_mongo()
    try:
        db = db_instance.db
        col = db["interview_questions"]

        # 1. Verify index status
        idxs = await col.list_search_indexes().to_list(length=10)
        print("1. Atlas Search Indexes:", [(i.get("name"), i.get("status")) for i in idxs])

        # 2. Unfiltered $vectorSearch top 5
        svc = RAGRetrievalService(db=db)
        top5 = await svc.retrieve(
            query_text="SQL joins, GROUP BY, and database indexing",
            limit=5,
        )
        print(f"\n2. Unfiltered $vectorSearch Top 5 (returned {len(top5)}):")
        for r in top5:
            print(
                f"   - {r.question_id} | score={r.similarity_score:.4f} | "
                f"ds={r.source_dataset} | domain={r.domain} | diff={r.difficulty} | lic={r.license}"
            )

        # 3. Filtered $vectorSearch (domain + difficulty + job_role)
        filtered = await svc.retrieve(
            query_text="Python algorithms and data structures",
            limit=3,
            domain="Programming Fundamentals",
            difficulty="easy",
            job_role="python",
        )
        print(f"\n3. Filtered $vectorSearch (domain='Programming Fundamentals', difficulty='easy', tag='python'): {len(filtered)} results")
        for r in filtered:
            print(f"   - {r.question_id} | score={r.similarity_score:.4f} | domain={r.domain} | diff={r.difficulty}")

        # 4. Exclusion test
        if top5:
            excluded_id = top5[0].question_id
            after_excl = await svc.retrieve(
                query_text="SQL joins, GROUP BY, and database indexing",
                limit=5,
                exclude_question_ids=[excluded_id],
            )
            still_present = any(r.question_id == excluded_id for r in after_excl)
            print(f"\n4. Exclusion Test (excluded '{excluded_id}'): still_present={still_present} (returned {len(after_excl)})")

        # 5. End-to-end Orchestrator + DecisionPolicy + QuestionGenerationAgent
        state = InterviewStateEngine.initialize_state(
            session_id="live_verify_sess",
            user_id="live_verify_user",
            job_title="Backend Developer",
            job_description="Python, FastAPI, PostgreSQL, SQL optimization",
        )
        decision = PolicyDecision(
            action="ASK_NEW_QUESTION",
            reason="Initial technical assessment turn",
            target_topic_id="top_sql",
            target_topic_name="SQL Optimization",
            target_difficulty="medium",
            remaining_quota=3,
            is_terminal=False,
        )
        gen_out = await orchestrator.generate_adaptive_question(
            state=state, decision=decision, db=db
        )
        print("\n5. QuestionGenerationAgent Integration:")
        print(f"   - mode: {gen_out.generation_mode}")
        print(f"   - rag_source_ids: {gen_out.rag_source_ids}")
        print(f"   - question_text: {gen_out.question_text[:180]}...")
    finally:
        await close_mongo_connection()


if __name__ == "__main__":
    asyncio.run(main())
