import uuid
import logging
from datetime import datetime, timezone
from typing import Any, Dict, List, Optional
from fastapi import HTTPException, status
from app.core.database import db_instance
from app.agents.candidate_job_analysis_agent import CandidateJobAnalysisAgent
from app.schemas.job_profile import (
    JobParseResponse,
    JobProfileCreate,
    JobProfileResponse,
    JobProfileUpdate,
    RecommendedRoleResponse,
)

logger = logging.getLogger("accesshire.job_profile_service")

_in_memory_job_profiles: Dict[str, Dict[str, Any]] = {}

PRACTICE_ROLE_TEMPLATES: List[Dict[str, Any]] = [
    {
        "role_id": "role_ai_engineer",
        "job_title": "AI Engineer",
        "job_domain": "Artificial Intelligence",
        "job_description": "Design and deploy LLM, RAG, and agentic AI systems using Python, LangChain, LangGraph, and vector databases.",
        "required_skills": ["Python", "LLM", "RAG", "Langchain", "Langgraph", "Fastapi", "Mongodb"],
        "recommended_experience_level": "intermediate",
    },
    {
        "role_id": "role_ml_engineer",
        "job_title": "Machine Learning Engineer",
        "job_domain": "Machine Learning",
        "job_description": "Build, train, evaluate, and serve ML models with PyTorch, Scikit-Learn, Pandas, and Docker.",
        "required_skills": ["Python", "Machine Learning", "Deep Learning", "Pytorch", "Scikit-Learn", "Pandas", "Docker"],
        "recommended_experience_level": "intermediate",
    },
    {
        "role_id": "role_python_backend",
        "job_title": "Python Backend Developer",
        "job_domain": "Backend Engineering",
        "job_description": "Develop scalable async REST APIs with FastAPI or Django, PostgreSQL/MongoDB, Redis, and unit testing.",
        "required_skills": ["Python", "Fastapi", "Django", "Postgresql", "Mongodb", "Redis", "Unit Testing"],
        "recommended_experience_level": "fresher",
    },
    {
        "role_id": "role_fullstack",
        "job_title": "Full Stack Developer",
        "job_domain": "Web Engineering",
        "job_description": "Build end-to-end web applications using React, TypeScript/JavaScript, Node.js or Python, and SQL/NoSQL.",
        "required_skills": ["React", "Javascript", "Typescript", "Node.js", "Python", "Rest Api", "Postgresql"],
        "recommended_experience_level": "fresher",
    },
    {
        "role_id": "role_frontend",
        "job_title": "Frontend Developer",
        "job_domain": "Frontend Engineering",
        "job_description": "Craft accessible, responsive user interfaces with React, JavaScript, TypeScript, Tailwind CSS, and WCAG.",
        "required_skills": ["React", "Javascript", "Typescript", "Html", "Css", "Tailwind", "Accessibility"],
        "recommended_experience_level": "fresher",
    },
    {
        "role_id": "role_data_analyst",
        "job_title": "Data Analyst",
        "job_domain": "Data Analytics",
        "job_description": "Analyze datasets, write SQL queries, build dashboards, and communicate insights using Python and Pandas.",
        "required_skills": ["SQL", "Python", "Pandas", "Numpy", "Postgresql"],
        "recommended_experience_level": "fresher",
    },
    {
        "role_id": "role_data_scientist",
        "job_title": "Data Scientist",
        "job_domain": "Data Science",
        "job_description": "Apply statistical modeling, machine learning, NLP, and experimentation using Python, Scikit-Learn, and SQL.",
        "required_skills": ["Python", "Machine Learning", "Scikit-Learn", "Pandas", "Numpy", "SQL", "NLP"],
        "recommended_experience_level": "intermediate",
    },
    {
        "role_id": "role_software_engineer",
        "job_title": "Software Engineer",
        "job_domain": "Software Engineering",
        "job_description": "Design, test, and maintain reliable software systems using clean architecture, Git, CI/CD, and system design.",
        "required_skills": ["Python", "Java", "Javascript", "Git", "Unit Testing", "System Design", "Docker"],
        "recommended_experience_level": "fresher",
    },
]


class JobProfileService:
    """Manages target job profiles, Agent 1 job parsing, and unbiased practice-role recommendations."""

    @classmethod
    def _now_iso(cls) -> str:
        return datetime.now(timezone.utc).isoformat()

    @classmethod
    async def _ensure_indexes(cls) -> None:
        db = db_instance.db
        if db is not None:
            try:
                await db.job_profiles.create_index([("user_id", 1), ("is_archived", 1), ("created_at", -1)])
                await db.job_profiles.create_index([("profile_id", 1)], unique=True)
            except Exception as exc:
                logger.debug("Index creation skipped or failed: %s", exc)

    @classmethod
    async def create_profile(cls, user_id: str, payload: JobProfileCreate) -> JobProfileResponse:
        await cls._ensure_indexes()
        now = cls._now_iso()
        profile_id = f"jp_{uuid.uuid4().hex[:10]}"
        skills = [s.strip() for s in payload.required_skills if s and s.strip()]
        if not skills and payload.job_description:
            skills = CandidateJobAnalysisAgent._extract_skills_from_text(payload.job_description)

        doc = {
            "profile_id": profile_id,
            "user_id": user_id,
            "job_title": payload.job_title.strip(),
            "job_domain": payload.job_domain.strip() or "Software Engineering",
            "job_description": payload.job_description.strip(),
            "required_skills": skills,
            "experience_level": payload.experience_level,
            "preferred_difficulty": payload.preferred_difficulty,
            "source": payload.source,
            "is_archived": False,
            "created_at": now,
            "updated_at": now,
        }

        db = db_instance.db
        if db is not None:
            try:
                await db.job_profiles.insert_one(doc)
                doc.pop("_id", None)
                return JobProfileResponse(**doc)
            except Exception as exc:
                logger.warning("MongoDB insert job_profile failed (%s); using in-memory store.", exc)

        _in_memory_job_profiles[profile_id] = doc
        return JobProfileResponse(**doc)

    @classmethod
    async def list_profiles(cls, user_id: str, include_archived: bool = False) -> List[JobProfileResponse]:
        query: Dict[str, Any] = {"user_id": user_id}
        if not include_archived:
            query["is_archived"] = False

        db = db_instance.db
        if db is not None:
            try:
                cursor = db.job_profiles.find(query).sort("created_at", -1)
                docs = await cursor.to_list(length=100)
                for d in docs:
                    d.pop("_id", None)
                return [JobProfileResponse(**d) for d in docs]
            except Exception as exc:
                logger.warning("MongoDB list job_profiles failed (%s); using in-memory store.", exc)

        results = [
            JobProfileResponse(**p)
            for p in _in_memory_job_profiles.values()
            if p.get("user_id") == user_id and (include_archived or not p.get("is_archived", False))
        ]
        results.sort(key=lambda x: x.created_at, reverse=True)
        return results

    @classmethod
    async def _get_owned_doc(cls, profile_id: str, user_id: str) -> Dict[str, Any]:
        doc: Optional[Dict[str, Any]] = None
        db = db_instance.db
        if db is not None:
            try:
                doc = await db.job_profiles.find_one({"profile_id": profile_id})
                if doc:
                    doc.pop("_id", None)
            except Exception as exc:
                logger.warning("MongoDB find job_profile failed (%s); checking in-memory store.", exc)

        if doc is None:
            doc = _in_memory_job_profiles.get(profile_id)

        if not doc:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Job profile '{profile_id}' not found.",
            )
        if doc.get("user_id") != user_id:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="You do not have permission to access this job profile.",
            )
        return doc

    @classmethod
    async def get_profile(cls, profile_id: str, user_id: str) -> JobProfileResponse:
        doc = await cls._get_owned_doc(profile_id, user_id)
        return JobProfileResponse(**doc)

    @classmethod
    async def update_profile(cls, profile_id: str, user_id: str, payload: JobProfileUpdate) -> JobProfileResponse:
        doc = await cls._get_owned_doc(profile_id, user_id)
        updates = payload.model_dump(exclude_unset=True)
        for k, v in updates.items():
            if v is not None:
                doc[k] = v.strip() if isinstance(v, str) else v
        doc["updated_at"] = cls._now_iso()

        db = db_instance.db
        if db is not None:
            try:
                await db.job_profiles.replace_one({"profile_id": profile_id}, doc, upsert=True)
                return JobProfileResponse(**doc)
            except Exception as exc:
                logger.warning("MongoDB update job_profile failed (%s); using in-memory store.", exc)

        _in_memory_job_profiles[profile_id] = doc
        return JobProfileResponse(**doc)

    @classmethod
    async def set_archive_status(cls, profile_id: str, user_id: str, is_archived: bool) -> JobProfileResponse:
        doc = await cls._get_owned_doc(profile_id, user_id)
        doc["is_archived"] = is_archived
        doc["updated_at"] = cls._now_iso()

        db = db_instance.db
        if db is not None:
            try:
                await db.job_profiles.replace_one({"profile_id": profile_id}, doc, upsert=True)
                return JobProfileResponse(**doc)
            except Exception as exc:
                logger.warning("MongoDB archive job_profile failed (%s); using in-memory store.", exc)

        _in_memory_job_profiles[profile_id] = doc
        return JobProfileResponse(**doc)

    @classmethod
    async def delete_profile(cls, profile_id: str, user_id: str) -> Dict[str, Any]:
        doc = await cls._get_owned_doc(profile_id, user_id)
        role_title = doc.get("job_title", "Deleted Role")

        # Safely detach job_profile_id on linked interview sessions while preserving role metadata
        db = db_instance.db
        if db is not None:
            try:
                await db.interview_sessions.update_many(
                    {"user_id": user_id, "job_profile_id": profile_id},
                    {"$set": {"job_profile_id": None, "archived_role_title": role_title}},
                )
                await db.job_profiles.delete_one({"profile_id": profile_id, "user_id": user_id})
                return {"status": "deleted", "profile_id": profile_id}
            except Exception as exc:
                logger.warning("MongoDB delete job_profile failed (%s); using in-memory store.", exc)

        _in_memory_job_profiles.pop(profile_id, None)
        return {"status": "deleted", "profile_id": profile_id}

    @classmethod
    def parse_job_description(cls, title: str, description: str) -> JobParseResponse:
        """Reuses Agent 1 (CandidateJobAnalysisAgent) to extract structured job metadata."""
        skills = CandidateJobAnalysisAgent._extract_skills_from_text(description)
        raw_level = CandidateJobAnalysisAgent._detect_experience_level(description)
        level_map = {"entry": "fresher", "mid": "intermediate", "senior": "advanced"}
        exp_level = level_map.get(raw_level, "intermediate")

        lower = (title + " " + description).lower()
        if any(k in lower for k in ("llm", "rag", "langchain", "ai engineer", "machine learning")):
            domain = "Artificial Intelligence & ML"
        elif any(k in lower for k in ("react", "frontend", "css", "tailwind")):
            domain = "Frontend Engineering"
        elif any(k in lower for k in ("data analyst", "data scientist", "pandas", "sql")):
            domain = "Data & Analytics"
        else:
            domain = "Software & Backend Engineering"

        inferred_title = title.strip() if title and title.strip() else f"{domain} Role"
        topics = skills[:5] if skills else ["Core Concepts", "Problem Solving"]

        return JobParseResponse(
            job_title=inferred_title,
            domain=domain,
            required_skills=skills,
            experience_level=exp_level,
            relevant_topics=topics,
        )

    @classmethod
    def get_recommendations(
        cls,
        candidate_skills: Optional[List[str]] = None,
        interests: Optional[List[str]] = None,
    ) -> List[RecommendedRoleResponse]:
        """
        Ranks curated practice-role templates strictly by skill overlap and interests.
        Never reads or uses disability_categories.
        """
        norm_skills = {s.strip().lower() for s in (candidate_skills or []) if s and s.strip()}
        norm_interests = {i.strip().lower() for i in (interests or []) if i and i.strip()}

        scored: List[RecommendedRoleResponse] = []
        for tpl in PRACTICE_ROLE_TEMPLATES:
            req_lower = {s.lower(): s for s in tpl["required_skills"]}
            matched = [orig for low, orig in req_lower.items() if low in norm_skills]
            overlap_pct = int((len(matched) / max(len(req_lower), 1)) * 100)

            interest_bonus = 0
            title_low = tpl["job_title"].lower()
            domain_low = tpl["job_domain"].lower()
            if any(i in title_low or i in domain_low for i in norm_interests):
                interest_bonus = 15

            score = min(100, overlap_pct + interest_bonus)
            scored.append(
                RecommendedRoleResponse(
                    role_id=tpl["role_id"],
                    job_title=tpl["job_title"],
                    job_domain=tpl["job_domain"],
                    job_description=tpl["job_description"],
                    required_skills=tpl["required_skills"],
                    recommended_experience_level=tpl["recommended_experience_level"],
                    match_score=score,
                    matched_skills=matched,
                    is_practice_role=True,
                )
            )

        scored.sort(key=lambda r: (r.match_score, len(r.matched_skills)), reverse=True)
        return scored
