import logging
import re
from typing import Any, Dict, List, Optional
from app.core.config import settings
from app.schemas.evaluation import AnswerEvaluationSchema

logger = logging.getLogger("accesshire.agents.evaluation")

DEFAULT_EVALUATION_RUBRIC = (
    "Evaluate technical correctness (40%), relevance to the question (25%), "
    "answer depth (20%), and conceptual understanding (15%). "
    "Accessibility rule: Never penalize stuttering, natural pauses, filler words, "
    "or repetitions that do not affect technical substance. "
    "Never make psychological or medical inferences. "
    "Evaluate technical understanding rather than communication style."
)

_FILLER_PATTERN = re.compile(
    r"\b(um+|uh+|er+|ah+|hmm+|you know|i mean|sort of|kind of|basically|actually)\b",
    re.IGNORECASE,
)
_PAUSE_PATTERN = re.compile(r"\[pause\]|\.\.\.+|—|--", re.IGNORECASE)
_STUTTER_PATTERN = re.compile(r"\b([a-zA-Z]{1,3})-(?=\1|[a-zA-Z]+)", re.IGNORECASE)
_REPEAT_WORD_PATTERN = re.compile(r"\b(\w+)(\s+\1)+\b", re.IGNORECASE)
_STOPWORDS = {
    "the", "and", "for", "with", "that", "this", "from", "into", "your", "what",
    "how", "why", "when", "where", "which", "would", "could", "should", "about",
    "have", "has", "had", "are", "was", "were", "can", "will", "not", "but",
    "use", "used", "using", "you", "they", "them", "their", "then", "than",
}


class AnswerEvaluationAgent:
    """
    Agent 5: Answer Evaluation Agent.
    Evaluates candidate answers against the current question, retrieved reference context,
    and evaluation rubric while enforcing strict accessibility fairness rules.
    """

    @staticmethod
    def normalize_accessible_text(text: str) -> str:
        """
        Remove speech disfluencies, filler words, pause markers, and accidental repetitions
        so they never penalize technical evaluation.
        """
        cleaned = _PAUSE_PATTERN.sub(" ", text or "")
        cleaned = _STUTTER_PATTERN.sub("", cleaned)
        cleaned = _FILLER_PATTERN.sub(" ", cleaned)
        cleaned = _REPEAT_WORD_PATTERN.sub(r"\1", cleaned)
        return re.sub(r"\s+", " ", cleaned).strip()

    @staticmethod
    def _extract_keywords(text: str) -> set[str]:
        tokens = re.findall(r"[a-zA-Z0-9_+#.-]{3,}", (text or "").lower())
        return {t for t in tokens if t not in _STOPWORDS}

    @classmethod
    def heuristic_evaluate(
        cls,
        question_text: str,
        candidate_answer: str,
        reference_context: Optional[str] = None,
        rubric: Optional[str] = None,
        difficulty: str = "medium",
        topic_name: str = "Core Fundamentals",
    ) -> AnswerEvaluationSchema:
        """Deterministic, accessibility-safe fallback evaluator."""
        cleaned_answer = cls.normalize_accessible_text(candidate_answer)
        answer_tokens = cls._extract_keywords(cleaned_answer)
        question_tokens = cls._extract_keywords(question_text)
        reference_tokens = cls._extract_keywords(reference_context or "")

        word_count = len(re.findall(r"\b\w+\b", cleaned_answer))

        if word_count == 0:
            return AnswerEvaluationSchema(
                technical_correctness_score=0.0,
                relevance_score=0.0,
                depth_score=0.0,
                conceptual_understanding_score=0.0,
                overall_score=0.0,
                actionable_feedback=["No technical substance was provided in the answer."],
                strengths=[],
                improvement_areas=[f"Provide a concrete explanation addressing {topic_name}."],
                rubric_summary=rubric or DEFAULT_EVALUATION_RUBRIC,
                evaluation_source="heuristic_fallback",
            )

        novel_tokens = answer_tokens - question_tokens
        q_overlap = len(answer_tokens & question_tokens) / max(len(question_tokens), 1)
        novel_ratio = len(novel_tokens) / max(len(answer_tokens), 1)

        # Detect answers that merely repeat or echo the question without technical explanation
        if (q_overlap >= 0.45 and (len(novel_tokens) <= 3 or novel_ratio < 0.45)) or len(novel_tokens) == 0:
            return AnswerEvaluationSchema(
                technical_correctness_score=10.0,
                relevance_score=20.0,
                depth_score=10.0,
                conceptual_understanding_score=10.0,
                overall_score=13.0,
                actionable_feedback=[
                    "Your response appears to repeat the question rather than answering it. Please explain the concepts, mechanisms, or examples in your own words."
                ],
                strengths=[],
                improvement_areas=[
                    f"Provide a substantive explanation addressing {topic_name} instead of repeating the prompt."
                ],
                rubric_summary=rubric or DEFAULT_EVALUATION_RUBRIC,
                evaluation_source="heuristic_fallback",
            )

        # Relevance: combine question-topic alignment with actual novel content
        relevance_score = min(100.0, max(15.0, 25.0 + q_overlap * 35.0 + min(40.0, len(novel_tokens) * 3.0)))

        # Technical correctness: score against reference_tokens if provided; never award points for merely echoing the question
        if reference_tokens:
            ref_overlap = len(novel_tokens & reference_tokens) / max(min(len(reference_tokens), 12), 1)
            full_ref_overlap = len(answer_tokens & reference_tokens) / max(min(len(reference_tokens), 12), 1)
            technical_correctness_score = min(100.0, max(15.0, 20.0 + (ref_overlap * 0.7 + full_ref_overlap * 0.3) * 80.0))
        else:
            # No reference context: rely on novel technical substance, not question echo
            technical_correctness_score = min(100.0, max(15.0, 20.0 + min(65.0, len(novel_tokens) * 4.5)))

        # Depth: substantive explanation length (question-echoes already handled above)
        depth_target = 30 if difficulty == "easy" else (45 if difficulty == "medium" else 65)
        depth_ratio = min(1.0, word_count / depth_target)
        depth_score = min(100.0, max(15.0, 20.0 + depth_ratio * 80.0))

        # Conceptual understanding: presence of causal/architectural reasoning terms in novel content
        reasoning_terms = {
            "because", "therefore", "tradeoff", "trade-off", "complexity", "latency",
            "throughput", "memory", "scale", "consistent", "consistency", "index",
            "cache", "async", "concurrent", "design", "example", "architecture",
            "event", "loop", "coroutine", "non-blocking", "thread", "process",
        }
        reasoning_hits = len(novel_tokens & reasoning_terms)
        conceptual_understanding_score = min(
            100.0,
            max(15.0, (technical_correctness_score * 0.6) + min(40.0, reasoning_hits * 10.0)),
        )

        overall_score = round(
            (technical_correctness_score * 0.40)
            + (relevance_score * 0.25)
            + (depth_score * 0.20)
            + (conceptual_understanding_score * 0.15),
            2,
        )

        strengths: List[str] = []
        improvement_areas: List[str] = []
        actionable_feedback: List[str] = []

        if relevance_score >= 65.0:
            strengths.append(f"Directly addresses the core {topic_name} question.")
        else:
            improvement_areas.append(f"Tie the explanation more directly to {topic_name}.")

        if technical_correctness_score >= 70.0:
            strengths.append("Demonstrates accurate technical terminology and concepts.")
        else:
            improvement_areas.append("Include more precise technical details and core mechanisms.")

        if depth_score < 60.0:
            improvement_areas.append("Expand with a concrete example, edge case, or trade-off.")
        else:
            strengths.append("Provides solid technical depth.")

        if improvement_areas:
            actionable_feedback.extend(improvement_areas)
        else:
            actionable_feedback.append("Strong, well-reasoned technical response.")

        return AnswerEvaluationSchema(
            technical_correctness_score=round(technical_correctness_score, 2),
            relevance_score=round(relevance_score, 2),
            depth_score=round(depth_score, 2),
            conceptual_understanding_score=round(conceptual_understanding_score, 2),
            overall_score=overall_score,
            actionable_feedback=actionable_feedback,
            strengths=strengths,
            improvement_areas=improvement_areas,
            rubric_summary=rubric or DEFAULT_EVALUATION_RUBRIC,
            evaluation_source="heuristic_fallback",
        )

    @classmethod
    async def evaluate(
        cls,
        question_text: str,
        candidate_answer: str,
        reference_context: Optional[str] = None,
        rubric: Optional[str] = None,
        difficulty: str = "medium",
        topic_name: str = "Core Fundamentals",
    ) -> Dict[str, Any]:
        """
        Evaluate a candidate's answer using Gemini structured output with a deterministic
        accessibility-safe fallback.
        """
        active_rubric = rubric or DEFAULT_EVALUATION_RUBRIC

        if not settings.LLM_API_KEY:
            logger.info("LLM_API_KEY not configured; using heuristic AnswerEvaluationAgent fallback.")
            schema = cls.heuristic_evaluate(
                question_text=question_text,
                candidate_answer=candidate_answer,
                reference_context=reference_context,
                rubric=active_rubric,
                difficulty=difficulty,
                topic_name=topic_name,
            )
            return {"evaluation": schema, "source": "heuristic_fallback"}

        try:
            from google import genai
            from google.genai import types

            client = genai.Client(api_key=settings.LLM_API_KEY)
            prompt = (
                "You are Agent 5 (Answer Evaluation Agent) for AccessHire AI.\n"
                "Evaluate the candidate's technical answer on a 0-100 scale.\n\n"
                f"RUBRIC:\n{active_rubric}\n\n"
                f"TOPIC: {topic_name} (Difficulty: {difficulty})\n"
                f"QUESTION:\n{question_text}\n\n"
                f"REFERENCE CONTEXT:\n{reference_context or 'None provided.'}\n\n"
                f"CANDIDATE ANSWER:\n{candidate_answer}\n\n"
                "IMPORTANT ACCESSIBILITY RULES:\n"
                "- Do NOT penalize stuttering, natural pauses, filler words, or repetitions.\n"
                "- Do NOT make psychological or medical inferences.\n"
                "- Evaluate technical understanding rather than communication style.\n"
            )

            response = client.models.generate_content(
                model=settings.LLM_MODEL,
                contents=prompt,
                config=types.GenerateContentConfig(
                    response_mime_type="application/json",
                    response_schema=AnswerEvaluationSchema,
                    temperature=0.1,
                ),
            )
            parsed = AnswerEvaluationSchema.model_validate_json(response.text)
            parsed.evaluation_source = "gemini"
            return {"evaluation": parsed, "source": "gemini"}
        except Exception as exc:
            logger.warning("Gemini evaluation failed (%s); falling back to heuristic evaluator.", exc)
            schema = cls.heuristic_evaluate(
                question_text=question_text,
                candidate_answer=candidate_answer,
                reference_context=reference_context,
                rubric=active_rubric,
                difficulty=difficulty,
                topic_name=topic_name,
            )
            return {"evaluation": schema, "source": "heuristic_fallback"}
