import logging
from collections import defaultdict
from typing import Any, Dict, List, Optional
from app.core.config import settings
from app.schemas.feedback import InterviewFeedbackSchema, TopicPerformanceSummary

logger = logging.getLogger("accesshire.agents.feedback")


class FeedbackAgent:
    """
    Agent 6: Feedback Agent.
    Synthesizes complete interview performance from Agent 5's per-question evaluations,
    producing constructive, accessibility-fair feedback.
    """

    @staticmethod
    def _performance_level(avg_score: Optional[float]) -> str:
        if avg_score is None:
            return "developing"
        if avg_score >= 80.0:
            return "strong"
        if avg_score >= 65.0:
            return "solid"
        if avg_score >= 45.0:
            return "developing"
        return "needs_improvement"

    @classmethod
    def heuristic_feedback(
        cls,
        job_title: str,
        questions: List[Dict[str, Any]],
        accessibility_settings: Optional[Dict[str, Any]] = None,
    ) -> InterviewFeedbackSchema:
        """Deterministic, accessibility-safe fallback feedback generator."""
        answered = [q for q in questions if q.get("status") == "answered"]
        if not answered:
            return InterviewFeedbackSchema(
                overall_feedback=(
                    f"No answers were submitted yet for the {job_title} interview. "
                    "Complete at least one question to receive detailed technical feedback."
                ),
                overall_performance_level="developing",
                average_score=None,
                key_strengths=[],
                areas_for_improvement=["Submit responses to interview questions to generate evaluation insights."],
                technical_performance_summary="No evaluated technical responses recorded.",
                communication_and_structure_feedback=(
                    "Answer structure feedback will be generated once responses are submitted."
                ),
                actionable_recommendations=["Attempt each question using your preferred input modality."],
                per_topic_performance=[],
                feedback_source="heuristic_fallback",
            )

        topic_buckets: Dict[str, List[Dict[str, Any]]] = defaultdict(list)
        all_scores: List[float] = []
        strengths: List[str] = []
        improvements: List[str] = []

        for q in answered:
            topic = q.get("topic_name", "Core Fundamentals")
            topic_buckets[topic].append(q)
            ev = q.get("evaluation") or {}
            score = ev.get("overall_turn_score")
            if score is not None:
                all_scores.append(float(score))
            raw = ev.get("raw_evaluator_output") or {}
            for s in raw.get("strengths", []):
                if s not in strengths:
                    strengths.append(s)
            for imp in raw.get("improvement_areas", []):
                if imp not in improvements:
                    improvements.append(imp)
            for note in ev.get("feedback_notes", []):
                if note not in improvements and (score is None or float(score) < 75.0):
                    improvements.append(note)

        avg_score = round(sum(all_scores) / len(all_scores), 2) if all_scores else None
        level = cls._performance_level(avg_score)

        per_topic: List[TopicPerformanceSummary] = []
        for topic_name, items in topic_buckets.items():
            t_scores = [
                float(i["evaluation"]["overall_turn_score"])
                for i in items
                if i.get("evaluation") and i["evaluation"].get("overall_turn_score") is not None
            ]
            t_avg = round(sum(t_scores) / len(t_scores), 2) if t_scores else None
            t_strengths = []
            t_imps = []
            if t_avg is not None and t_avg >= 70.0:
                t_strengths.append(f"Demonstrated solid command of {topic_name}.")
            elif t_avg is not None:
                t_imps.append(f"Review core concepts and trade-offs in {topic_name}.")
            per_topic.append(
                TopicPerformanceSummary(
                    topic_name=topic_name,
                    questions_answered=len(items),
                    average_score=t_avg,
                    strengths=t_strengths,
                    improvement_areas=t_imps,
                )
            )

        if not strengths:
            strengths.append("Engaged with the technical prompts across the session.")
        if not improvements:
            improvements.append("Continue practicing deeper architectural trade-offs and edge cases.")

        recommendations = [
            f"Focus practice on: {improvements[0]}",
            "Use concrete examples and complexity/trade-off explanations when answering.",
        ]

        return InterviewFeedbackSchema(
            overall_feedback=(
                f"Completed {len(answered)} of {len(questions)} questions for {job_title} "
                f"with an overall {level.replace('_', ' ')} performance"
                + (f" (average score: {avg_score}/100)." if avg_score is not None else ".")
            ),
            overall_performance_level=level,
            average_score=avg_score,
            key_strengths=strengths[:5],
            areas_for_improvement=improvements[:5],
            technical_performance_summary=(
                f"Evaluated {len(all_scores)} answered turn(s) across {len(topic_buckets)} topic(s)."
            ),
            communication_and_structure_feedback=(
                "Evaluated strictly on technical substance and answer structure, "
                "without penalizing pauses, filler words, repetition, or modality."
            ),
            actionable_recommendations=recommendations,
            per_topic_performance=per_topic,
            feedback_source="heuristic_fallback",
        )

    @classmethod
    async def generate(
        cls,
        job_title: str,
        questions: List[Dict[str, Any]],
        accessibility_settings: Optional[Dict[str, Any]] = None,
    ) -> Dict[str, Any]:
        """Generate structured interview feedback using Gemini with deterministic fallback."""
        answered = [q for q in questions if q.get("status") == "answered"]
        if not answered or not settings.LLM_API_KEY:
            schema = cls.heuristic_feedback(
                job_title=job_title,
                questions=questions,
                accessibility_settings=accessibility_settings,
            )
            return {"feedback": schema, "source": "heuristic_fallback"}

        try:
            from google import genai
            from google.genai import types

            client = genai.Client(api_key=settings.LLM_API_KEY)
            turns_summary = []
            for q in answered:
                ev = q.get("evaluation") or {}
                turns_summary.append(
                    f"Turn {q.get('turn_index')} | Topic: {q.get('topic_name')} | "
                    f"Difficulty: {q.get('difficulty')} | "
                    f"Score: {ev.get('overall_turn_score')} | "
                    f"Notes: {ev.get('feedback_notes', [])}\n"
                    f"Question: {q.get('question_text')}\n"
                    f"Answer: {q.get('candidate_answer')}"
                )

            prompt = (
                "You are Agent 6 (Feedback Agent) for AccessHire AI.\n"
                f"Synthesize constructive, actionable interview feedback for role: {job_title}.\n\n"
                "ACCESSIBILITY RULES:\n"
                "- Do NOT penalize stuttering, natural pauses, filler words, repetition, or alternative communication methods.\n"
                "- Do NOT make psychological or medical inferences.\n"
                "- Base feedback on technical substance and answer structure.\n\n"
                "EVALUATED TURNS:\n" + "\n---\n".join(turns_summary)
            )

            response = client.models.generate_content(
                model=settings.LLM_MODEL,
                contents=prompt,
                config=types.GenerateContentConfig(
                    response_mime_type="application/json",
                    response_schema=InterviewFeedbackSchema,
                    temperature=0.2,
                ),
            )
            parsed = InterviewFeedbackSchema.model_validate_json(response.text)
            parsed.feedback_source = "gemini"
            return {"feedback": parsed, "source": "gemini"}
        except Exception as exc:
            logger.warning("Gemini feedback generation failed (%s); using heuristic fallback.", exc)
            schema = cls.heuristic_feedback(
                job_title=job_title,
                questions=questions,
                accessibility_settings=accessibility_settings,
            )
            return {"feedback": schema, "source": "heuristic_fallback"}
