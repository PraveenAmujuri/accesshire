"""
Agent 4: Question Generation Agent for AccessHire AI
Generates adaptive, accessible interview questions grounded in retrieved
MongoDB Atlas RAG context and driven by DecisionPolicyAgent actions.
"""

import json
import logging
import uuid
from typing import Any, Dict, List, Optional

from google import genai
from google.genai import types
from pydantic import BaseModel, Field

from app.core.config import settings
from app.schemas.policy import PolicyDecision
from app.schemas.state import InterviewState
from app.services.rag_retrieval_service import RetrievedQuestion

logger = logging.getLogger("accesshire.question_generation_agent")


class GeneratedQuestionOutput(BaseModel):
    question_id: str
    question_text: str
    simplified_question_text: Optional[str] = None
    topic_id: str
    topic_name: str
    difficulty: str
    action_type: str
    rag_source_ids: List[str] = Field(default_factory=list)
    rag_sources_metadata: List[Dict[str, Any]] = Field(default_factory=list)
    generation_mode: str = "rag_gemini"


class QuestionGenerationAgent:
    """
    Agent 4: Generates the next interview question based on:
    - DecisionPolicyAgent action (ASK_NEW_QUESTION, ASK_FOLLOW_UP, INCREASE_DIFFICULTY, etc.)
    - Current InterviewState (previous turns, accessibility preferences)
    - Retrieved RAG context from MongoDB Atlas `interview_questions`
    """

    @staticmethod
    def _build_prompt(
        state: InterviewState,
        decision: PolicyDecision,
        retrieved: List[RetrievedQuestion],
    ) -> str:
        context_blocks = []
        for idx, item in enumerate(retrieved[:3], start=1):
            ans_preview = (item.answer_or_solution or "")[:300]
            context_blocks.append(
                f"[Reference {idx}] (ID: {item.question_id}, Source: {item.source_dataset}, "
                f"Difficulty: {item.difficulty}, Score: {item.similarity_score:.3f})\n"
                f"Q: {item.question[:400]}\n"
                f"Reference Answer: {ans_preview}"
            )
        rag_context = "\n\n".join(context_blocks) if context_blocks else "No external RAG context retrieved."

        a11y_note = (
            "Use clear, concise, accessible language (simplified_language=True)."
            if state.accessibility.simplified_language
            else "Use standard professional technical interview phrasing."
        )

        last_turn_info = ""
        answered = [t for t in state.turns if t.status == "answered"]
        if answered:
            lt = answered[-1]
            last_turn_info = (
                f"Previous Question: {lt.question_text[:250]}\n"
                f"Candidate Answer: {(lt.candidate_answer or '')[:300]}"
            )

        return (
            f"You are an expert technical interviewer for AccessHire AI.\n"
            f"Target Role: {state.job_title}\n"
            f"Policy Action: {decision.action}\n"
            f"Policy Reason: {decision.reason}\n"
            f"Target Topic: {decision.target_topic_name}\n"
            f"Target Difficulty: {decision.target_difficulty}\n"
            f"Accessibility: {a11y_note}\n\n"
            f"{last_turn_info}\n\n"
            f"Retrieved Reference Material:\n{rag_context}\n\n"
            f"Generate ONE adaptive interview question matching the Policy Action and Target Difficulty. "
            f"Return JSON with keys: 'question_text' (string) and 'simplified_question_text' (string)."
        )

    @classmethod
    async def generate(
        cls,
        state: InterviewState,
        decision: PolicyDecision,
        retrieved: List[RetrievedQuestion],
        genai_client: Optional[Any] = None,
    ) -> GeneratedQuestionOutput:
        """Generate an adaptive question using Gemini grounded in RAG context, with heuristic fallback."""
        rag_ids = [r.question_id for r in retrieved]
        rag_meta = [
            {
                "question_id": r.question_id,
                "source_dataset": r.source_dataset,
                "source_reference": r.source_reference,
                "license": r.license,
                "similarity_score": r.similarity_score,
            }
            for r in retrieved
        ]
        q_id = f"gen_{uuid.uuid4().hex[:10]}"

        client = genai_client
        if client is None and settings.LLM_API_KEY:
            client = genai.Client(api_key=settings.LLM_API_KEY)

        if client is not None:
            try:
                prompt = cls._build_prompt(state, decision, retrieved)
                resp = client.models.generate_content(
                    model=settings.LLM_MODEL,
                    contents=prompt,
                    config=types.GenerateContentConfig(
                        response_mime_type="application/json",
                        temperature=0.4,
                    ),
                )
                parsed = json.loads(resp.text)
                q_text = (parsed.get("question_text") or "").strip()
                simp_text = (parsed.get("simplified_question_text") or q_text).strip()
                if q_text:
                    return GeneratedQuestionOutput(
                        question_id=q_id,
                        question_text=q_text,
                        simplified_question_text=simp_text,
                        topic_id=decision.target_topic_id,
                        topic_name=decision.target_topic_name,
                        difficulty=decision.target_difficulty,
                        action_type=decision.action,
                        rag_source_ids=rag_ids,
                        rag_sources_metadata=rag_meta,
                        generation_mode="rag_gemini",
                    )
            except Exception as exc:
                logger.warning("Gemini question generation failed (%s); using heuristic fallback.", exc)

        return cls.heuristic_generate(state, decision, retrieved, q_id, rag_ids, rag_meta)

    @classmethod
    def heuristic_generate(
        cls,
        state: InterviewState,
        decision: PolicyDecision,
        retrieved: List[RetrievedQuestion],
        q_id: Optional[str] = None,
        rag_ids: Optional[List[str]] = None,
        rag_meta: Optional[List[Dict[str, Any]]] = None,
    ) -> GeneratedQuestionOutput:
        """Deterministic fallback using top retrieved RAG question or policy-aware template."""
        q_id = q_id or f"gen_{uuid.uuid4().hex[:10]}"
        rag_ids = rag_ids if rag_ids is not None else [r.question_id for r in retrieved]
        rag_meta = rag_meta if rag_meta is not None else []

        if decision.action == "CLARIFY_QUESTION":
            answered = [t for t in state.turns if t.status == "answered"]
            prev_q = answered[-1].question_text if answered else decision.target_topic_name
            q_text = f"Let me rephrase that more simply: In {decision.target_topic_name}, can you explain the core concept behind: {prev_q}"
        elif decision.action == "ASK_FOLLOW_UP":
            q_text = f"Can you go deeper into {decision.target_topic_name} and walk through a concrete example or edge case?"
        elif retrieved:
            q_text = retrieved[0].question
        else:
            q_text = f"At a {decision.target_difficulty} level, explain a key architectural or problem-solving concept in {decision.target_topic_name}."

        return GeneratedQuestionOutput(
            question_id=q_id,
            question_text=q_text,
            simplified_question_text=q_text,
            topic_id=decision.target_topic_id,
            topic_name=decision.target_topic_name,
            difficulty=decision.target_difficulty,
            action_type=decision.action,
            rag_source_ids=rag_ids,
            rag_sources_metadata=rag_meta,
            generation_mode="rag_heuristic_fallback",
        )
