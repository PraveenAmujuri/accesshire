import logging
from collections import defaultdict
from typing import Any, Dict, List, Optional
from app.core.config import settings
from app.schemas.skill_gap import SkillGapItem, SkillGapLearningSchema

logger = logging.getLogger("accesshire.agents.skill_gap")


class SkillGapLearningAgent:
    """
    Agent 7: Skill Gap & Learning Agent.
    Identifies technical skill gaps from Agent 5 evaluations and Agent 6 feedback,
    distinguishes insufficient evidence, and builds a prioritized learning plan.
    """

    @staticmethod
    def _severity_from_score(score: float) -> str:
        if score < 45.0:
            return "high"
        if score < 70.0:
            return "medium"
        return "low"

    @classmethod
    def heuristic_analyze(
        cls,
        job_title: str,
        questions: List[Dict[str, Any]],
        feedback: Optional[Dict[str, Any]] = None,
    ) -> SkillGapLearningSchema:
        """Deterministic, accessibility-safe fallback skill-gap analyzer."""
        topic_scores: Dict[str, List[float]] = defaultdict(list)
        topic_evidence: Dict[str, List[str]] = defaultdict(list)
        insufficient: List[str] = []

        for q in questions:
            topic = q.get("topic_name", "Core Fundamentals")
            ev = q.get("evaluation") or {}
            score = ev.get("overall_turn_score")
            if q.get("status") != "answered" or score is None:
                if topic not in insufficient:
                    insufficient.append(f"{topic} (no evaluated answer recorded)")
                continue

            topic_scores[topic].append(float(score))
            notes = ev.get("feedback_notes") or []
            if notes:
                topic_evidence[topic].append(f"Turn {q.get('turn_index')}: {notes[0]} (score {score}/100)")
            else:
                topic_evidence[topic].append(f"Turn {q.get('turn_index')}: scored {score}/100")

        if not topic_scores:
            return SkillGapLearningSchema(
                overall_assessment=(
                    f"Insufficient evaluated interview evidence for {job_title} to identify confirmed skill gaps."
                ),
                identified_gaps=[],
                insufficient_evidence_areas=insufficient or ["All planned interview topics"],
                learning_progression=[
                    "Complete at least one evaluated interview turn to generate a targeted learning plan."
                ],
                analysis_source="heuristic_fallback",
            )

        raw_gaps: List[tuple[float, SkillGapItem]] = []
        for topic, scores in topic_scores.items():
            avg = round(sum(scores) / len(scores), 2)
            if avg < 75.0:
                severity = cls._severity_from_score(avg)
                raw_gaps.append(
                    (
                        avg,
                        SkillGapItem(
                            skill_name=f"{topic} Fundamentals & Application",
                            related_topic=topic,
                            severity=severity,
                            priority_rank=1,
                            evidence=topic_evidence[topic],
                            explanation=(
                                f"Average evaluated score in {topic} was {avg}/100, indicating room to strengthen "
                                "technical depth and concrete trade-off explanations."
                            ),
                            recommended_activities=[
                                f"Review core architecture patterns and failure modes in {topic}.",
                                f"Walk through 2-3 real-world {topic} design scenarios.",
                            ],
                            practice_exercises=[
                                f"Write and explain a concise {topic} implementation with time/space trade-offs."
                            ],
                            measurable_goal=f"Achieve >= 75/100 on {topic} mock questions in the next practice session.",
                        ),
                    )
                )

        raw_gaps.sort(key=lambda item: item[0])
        gaps: List[SkillGapItem] = []
        for idx, (_, gap) in enumerate(raw_gaps, start=1):
            gap.priority_rank = idx
            gaps.append(gap)

        progression = (
            [f"Step {g.priority_rank}: Address {g.related_topic} ({g.severity} priority)" for g in gaps]
            if gaps
            else ["Maintain current strengths and practice advanced system-level trade-offs."]
        )

        return SkillGapLearningSchema(
            overall_assessment=(
                f"Identified {len(gaps)} prioritized skill gap(s) for {job_title} based on "
                f"{sum(len(v) for v in topic_scores.values())} evaluated turn(s)."
            ),
            identified_gaps=gaps,
            insufficient_evidence_areas=insufficient,
            learning_progression=progression,
            analysis_source="heuristic_fallback",
        )

    @classmethod
    async def analyze(
        cls,
        job_title: str,
        questions: List[Dict[str, Any]],
        feedback: Optional[Dict[str, Any]] = None,
    ) -> Dict[str, Any]:
        """Generate structured skill-gap & learning plan using Gemini with deterministic fallback."""
        has_eval = any(
            q.get("status") == "answered" and (q.get("evaluation") or {}).get("overall_turn_score") is not None
            for q in questions
        )
        if not has_eval or not settings.LLM_API_KEY:
            schema = cls.heuristic_analyze(job_title=job_title, questions=questions, feedback=feedback)
            return {"skill_gap_plan": schema, "source": "heuristic_fallback"}

        try:
            from google import genai
            from google.genai import types

            client = genai.Client(api_key=settings.LLM_API_KEY)
            prompt = (
                "You are Agent 7 (Skill Gap & Learning Agent) for AccessHire AI.\n"
                f"Analyze technical skill gaps and create a prioritized learning plan for role: {job_title}.\n\n"
                "RULES:\n"
                "- Base gaps strictly on evaluated answers; list unanswered/unevaluated topics under insufficient_evidence_areas.\n"
                "- Do NOT make psychological or medical inferences.\n"
                "- Respect accessibility accommodations.\n\n"
                f"QUESTIONS & EVALUATIONS:\n{questions}\n\n"
                f"AGENT 6 FEEDBACK:\n{feedback or 'None provided.'}\n"
            )

            response = client.models.generate_content(
                model=settings.LLM_MODEL,
                contents=prompt,
                config=types.GenerateContentConfig(
                    response_mime_type="application/json",
                    response_schema=SkillGapLearningSchema,
                    temperature=0.2,
                ),
            )
            parsed = SkillGapLearningSchema.model_validate_json(response.text)
            parsed.analysis_source = "gemini"
            return {"skill_gap_plan": parsed, "source": "gemini"}
        except Exception as exc:
            logger.warning("Gemini skill-gap analysis failed (%s); using heuristic fallback.", exc)
            schema = cls.heuristic_analyze(job_title=job_title, questions=questions, feedback=feedback)
            return {"skill_gap_plan": schema, "source": "heuristic_fallback"}
