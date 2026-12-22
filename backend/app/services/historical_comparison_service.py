import logging
from typing import Any, Dict, List, Optional
from app.core.database import db_instance

logger = logging.getLogger("accesshire.historical_comparison")

_DIFFICULTY_RANK = {"easy": 1, "medium": 2, "hard": 3}


class HistoricalComparisonService:
    """
    Compares completed interview sessions within the exact same user_id,
    job_profile_id, and rubric_version, accounting for difficulty differences.
    """

    @staticmethod
    def _extract_session_metrics(session: Dict[str, Any]) -> Optional[Dict[str, Any]]:
        state = session.get("interview_state") or {}
        turns = state.get("turns") or session.get("questions") or []
        scores: List[float] = []
        topic_scores: Dict[str, List[float]] = {}

        for t in turns:
            ev = t.get("evaluation") or {}
            score = ev.get("overall_turn_score")
            if score is None:
                score = ev.get("overall_score")
            if score is None:
                score = ev.get("score")
            if isinstance(score, (int, float)):
                scores.append(float(score))
                topic = t.get("topic_name") or "General"
                topic_scores.setdefault(topic, []).append(float(score))

        if not scores:
            return None

        avg_score = round(sum(scores) / len(scores), 2)
        topic_avgs = {k: round(sum(v) / len(v), 2) for k, v in topic_scores.items()}
        difficulty = (
            session.get("current_difficulty")
            or session.get("preferred_difficulty")
            or state.get("current_difficulty")
            or "medium"
        )
        return {
            "session_id": session.get("session_id"),
            "created_at": session.get("created_at", ""),
            "average_score": avg_score,
            "topic_scores": topic_avgs,
            "difficulty": difficulty,
            "rubric_version": session.get("rubric_version") or "v1",
        }

    @classmethod
    def compare_session(
        cls,
        current_session: Dict[str, Any],
        candidate_sessions: List[Dict[str, Any]],
    ) -> Dict[str, Any]:
        user_id = current_session.get("user_id")
        job_profile_id = current_session.get("job_profile_id")
        rubric_version = current_session.get("rubric_version") or "v1"

        if not job_profile_id:
            return {
                "insufficient_evidence": True,
                "comparable_session_count": 0,
                "job_profile_id": None,
                "rubric_version": rubric_version,
                "reason": "Session is not linked to a saved job profile.",
            }

        comparable: List[Dict[str, Any]] = []
        for s in candidate_sessions:
            if s.get("user_id") != user_id:
                continue
            if s.get("job_profile_id") != job_profile_id:
                continue
            if (s.get("rubric_version") or "v1") != rubric_version:
                continue
            if s.get("status") != "completed":
                continue
            metrics = cls._extract_session_metrics(s)
            if metrics is not None:
                comparable.append(metrics)

        comparable.sort(key=lambda m: m.get("created_at", ""))

        if len(comparable) < 2:
            return {
                "insufficient_evidence": True,
                "comparable_session_count": len(comparable),
                "job_profile_id": job_profile_id,
                "rubric_version": rubric_version,
                "reason": "Fewer than two comparable completed sessions with evaluation scores exist for this job profile and rubric version.",
            }

        prev = comparable[-2]
        curr = comparable[-1]
        delta = round(curr["average_score"] - prev["average_score"], 2)

        prev_rank = _DIFFICULTY_RANK.get(prev["difficulty"], 2)
        curr_rank = _DIFFICULTY_RANK.get(curr["difficulty"], 2)
        difficulty_changed = prev_rank != curr_rank
        if curr_rank > prev_rank:
            fairness_note = f"Difficulty increased from {prev['difficulty']} to {curr['difficulty']}; evaluate score changes in context."
        elif curr_rank < prev_rank:
            fairness_note = f"Difficulty decreased from {prev['difficulty']} to {curr['difficulty']}; higher scores may reflect easier questions."
        else:
            fairness_note = f"Both sessions were conducted at {curr['difficulty']} difficulty."

        improved_topics: List[str] = []
        declined_topics: List[str] = []
        consistent_topics: List[str] = []
        persistent_gaps: List[str] = []
        new_strengths: List[str] = []

        all_topics = set(prev["topic_scores"].keys()) | set(curr["topic_scores"].keys())
        for topic in sorted(all_topics):
            p_val = prev["topic_scores"].get(topic)
            c_val = curr["topic_scores"].get(topic)
            if p_val is not None and c_val is not None:
                diff = round(c_val - p_val, 2)
                if diff >= 0.5:
                    improved_topics.append(topic)
                    if c_val >= 7.0 and p_val < 7.0:
                        new_strengths.append(topic)
                elif diff <= -0.5:
                    declined_topics.append(topic)
                else:
                    consistent_topics.append(topic)
                if p_val < 6.0 and c_val < 6.0:
                    persistent_gaps.append(topic)
            elif c_val is not None and c_val >= 7.5:
                new_strengths.append(topic)

        return {
            "insufficient_evidence": False,
            "comparable_session_count": len(comparable),
            "job_profile_id": job_profile_id,
            "rubric_version": rubric_version,
            "latest_session_id": curr["session_id"],
            "previous_session_id": prev["session_id"],
            "latest_score": curr["average_score"],
            "previous_score": prev["average_score"],
            "score_delta": delta,
            "difficulty_changed": difficulty_changed,
            "previous_difficulty": prev["difficulty"],
            "latest_difficulty": curr["difficulty"],
            "fairness_note": fairness_note,
            "improved_topics": improved_topics,
            "declined_topics": declined_topics,
            "consistent_topics": consistent_topics,
            "new_strengths": new_strengths,
            "persistent_skill_gaps": persistent_gaps,
        }

    @classmethod
    async def get_job_profile_progress(cls, user_id: str, profile_id: str) -> Dict[str, Any]:
        from app.services.job_profile_service import JobProfileService
        from app.services.interview_service import _in_memory_sessions

        profile = await JobProfileService.get_profile(profile_id, user_id)

        sessions: List[Dict[str, Any]] = []
        db = db_instance.db
        if db is not None:
            try:
                cursor = db.interview_sessions.find({"user_id": user_id, "job_profile_id": profile_id})
                docs = await cursor.to_list(length=100)
                for d in docs:
                    d.pop("_id", None)
                sessions = docs
            except Exception as exc:
                logger.warning("MongoDB progress query failed (%s); using in-memory store.", exc)

        if not sessions:
            sessions = [
                s for s in _in_memory_sessions.values()
                if s.get("user_id") == user_id and s.get("job_profile_id") == profile_id
            ]

        completed = [s for s in sessions if s.get("status") == "completed"]
        completed.sort(key=lambda s: s.get("created_at", ""))

        timeline = []
        for s in completed:
            m = cls._extract_session_metrics(s)
            if m:
                timeline.append(m)

        latest_comparison = (
            cls.compare_session(completed[-1], completed)
            if completed
            else {
                "insufficient_evidence": True,
                "comparable_session_count": 0,
                "job_profile_id": profile_id,
                "rubric_version": "v1",
                "reason": "No completed sessions found for this job profile.",
            }
        )

        return {
            "job_profile_id": profile_id,
            "job_title": profile.job_title,
            "total_sessions": len(sessions),
            "completed_sessions": len(completed),
            "timeline": timeline,
            "latest_comparison": latest_comparison,
        }
