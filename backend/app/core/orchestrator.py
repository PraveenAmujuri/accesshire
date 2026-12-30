import logging
from typing import Dict, Any, List, Optional
from app.schemas.analysis import CandidateJobAnalysisSchema
from app.schemas.planner import InterviewPlanSchema
from app.schemas.state import InterviewState, TurnEvaluation

logger = logging.getLogger("accesshire.orchestrator")

class CentralOrchestrator:
    """
    Central Orchestrator & Supervisor Component:
    - Coordinates execution of multi-agent tasks (Agent 1, Agent 2, etc.)
    - Manages lifecycle state transitions via the centralized InterviewStateEngine
    - Monitors agent outputs and validates structured Pydantic responses
    - Implements retries and controlled fallback heuristics
    - Logs telemetry for system observability
    """

    def __init__(self):
        self.logger = logger

    async def execute_task_with_resilience(
        self,
        task_name: str,
        agent_callable,
        state_payload: Dict[str, Any],
        max_retries: int = 2,
        fallback_handler: Optional[Any] = None
    ) -> Dict[str, Any]:
        """
        Executes an agent task with error trapping, retries, and fallback to ensure
        one failed LLM call does not crash the interview session.
        """
        self.logger.info("CentralOrchestrator: Dispatching task '%s'", task_name)
        attempts = 0
        while attempts <= max_retries:
            try:
                attempts += 1
                result = await agent_callable(state_payload)
                self.logger.info("CentralOrchestrator: Task '%s' completed successfully.", task_name)
                return result
            except Exception as exc:
                from fastapi import HTTPException
                if isinstance(exc, HTTPException):
                    raise
                self.logger.error(
                    "CentralOrchestrator: Error executing '%s' (Attempt %d/%d): %s",
                    task_name, attempts, max_retries + 1, exc
                )
                if attempts > max_retries:
                    if fallback_handler:
                        self.logger.warning("CentralOrchestrator: Triggering fallback handler for '%s'", task_name)
                        return await fallback_handler(state_payload)
                    raise exc

    async def run_candidate_job_analysis(
        self,
        resume_text: str,
        job_description: str,
        job_title: str = ""
    ) -> Dict[str, Any]:
        """Runs Agent 1 (Candidate & Job Analysis) with orchestrator resilience and fallbacks."""
        async def agent_task(payload):
            from app.agents.candidate_job_analysis_agent import CandidateJobAnalysisAgent
            return await CandidateJobAnalysisAgent.analyze(
                resume_text=payload["resume_text"],
                job_description=payload["job_description"],
                job_title=payload.get("job_title", "")
            )

        async def fallback_task(payload):
            from app.agents.candidate_job_analysis_agent import CandidateJobAnalysisAgent
            schema = CandidateJobAnalysisAgent.heuristic_analysis(
                resume_text=payload["resume_text"],
                job_description=payload["job_description"],
                job_title=payload.get("job_title", "")
            )
            return {"analysis": schema, "source": "heuristic_fallback"}

        payload = {
            "resume_text": resume_text,
            "job_description": job_description,
            "job_title": job_title
        }

        return await self.execute_task_with_resilience(
            task_name="candidate_job_analysis",
            agent_callable=agent_task,
            state_payload=payload,
            max_retries=1,
            fallback_handler=fallback_task
        )

    async def run_interview_planner(
        self,
        job_title: str,
        job_description: str,
        target_question_count: int = 3,
        analysis: Optional[CandidateJobAnalysisSchema] = None,
        simplified_language: bool = False,
        extended_time: bool = True,
        voice_enabled: bool = False,
        experience_level: Optional[str] = None,
        preferred_difficulty: Optional[str] = None,
        required_skills: Optional[List[str]] = None,
        accommodations: Optional[Dict[str, Any]] = None,
    ) -> Dict[str, Any]:
        """Runs Agent 2 (Interview Planner Agent) with orchestrator resilience and fallbacks."""
        async def agent_task(payload):
            from app.agents.interview_planner_agent import InterviewPlannerAgent
            return await InterviewPlannerAgent.plan(
                job_title=payload["job_title"],
                job_description=payload["job_description"],
                target_question_count=payload["target_question_count"],
                analysis=payload.get("analysis"),
                simplified_language=payload.get("simplified_language", False),
                extended_time=payload.get("extended_time", True),
                voice_enabled=payload.get("voice_enabled", False),
                experience_level=payload.get("experience_level"),
                preferred_difficulty=payload.get("preferred_difficulty"),
                required_skills=payload.get("required_skills"),
                accommodations=payload.get("accommodations"),
            )

        async def fallback_task(payload):
            from app.agents.interview_planner_agent import InterviewPlannerAgent
            schema = InterviewPlannerAgent.heuristic_plan(
                job_title=payload["job_title"],
                job_description=payload["job_description"],
                target_question_count=payload["target_question_count"],
                analysis=payload.get("analysis"),
                simplified_language=payload.get("simplified_language", False),
                extended_time=payload.get("extended_time", True),
                voice_enabled=payload.get("voice_enabled", False),
                experience_level=payload.get("experience_level"),
                preferred_difficulty=payload.get("preferred_difficulty"),
                required_skills=payload.get("required_skills"),
                accommodations=payload.get("accommodations"),
            )
            return {"plan": schema, "source": "heuristic_fallback"}

        payload = {
            "job_title": job_title,
            "job_description": job_description,
            "target_question_count": target_question_count,
            "analysis": analysis,
            "simplified_language": simplified_language,
            "extended_time": extended_time,
            "voice_enabled": voice_enabled,
            "experience_level": experience_level,
            "preferred_difficulty": preferred_difficulty,
            "required_skills": required_skills,
            "accommodations": accommodations,
        }

        return await self.execute_task_with_resilience(
            task_name="interview_planner",
            agent_callable=agent_task,
            state_payload=payload,
            max_retries=1,
            fallback_handler=fallback_task
        )

    def initialize_interview_state(
        self,
        session_id: str,
        user_id: str,
        job_title: str,
        job_description: str,
        resume_id: Optional[str] = None,
        plan: Optional[InterviewPlanSchema] = None,
        questions: Optional[list] = None,
        accessibility_settings: Optional[Dict[str, Any]] = None,
        storage_mode: str = "mongodb",
    ) -> InterviewState:
        """Initializes standardized interview state using the InterviewStateEngine."""
        from app.services.state_engine import InterviewStateEngine
        self.logger.info("CentralOrchestrator: Initializing interview state for session '%s'", session_id)
        return InterviewStateEngine.initialize_state(
            session_id=session_id,
            user_id=user_id,
            job_title=job_title,
            job_description=job_description,
            resume_id=resume_id,
            plan=plan,
            questions=questions,
            accessibility_settings=accessibility_settings,
            storage_mode=storage_mode,
        )

    def update_state_on_answer(
        self,
        state: InterviewState,
        question_id: Optional[str],
        answer_text: str,
        modality: str = "text",
        duration_seconds: Optional[int] = None,
        evaluation: Optional[TurnEvaluation] = None,
    ) -> InterviewState:
        """Dispatches answer recording and state advancement to the InterviewStateEngine."""
        from app.services.state_engine import InterviewStateEngine
        self.logger.info("CentralOrchestrator: Updating state for session '%s' on turn %d", state.session_id, state.current_turn)
        return InterviewStateEngine.record_answer_and_progress(
            state=state,
            question_id=question_id,
            answer_text=answer_text,
            modality=modality,
            duration_seconds=duration_seconds,
            evaluation=evaluation,
        )

    def end_state_early(self, state: InterviewState) -> InterviewState:
        """Dispatches early termination to the InterviewStateEngine."""
        from app.services.state_engine import InterviewStateEngine
        self.logger.info("CentralOrchestrator: Ending state early for session '%s'", state.session_id)
        return InterviewStateEngine.end_interview_early(state)

    def evaluate_decision_policy(
        self,
        state: InterviewState,
        plan: Optional[InterviewPlanSchema] = None,
        accommodations: Optional[Dict[str, Any]] = None,
    ) -> Any:
        """
        Executes the Adaptive Decision Policy Agent to select the next interview action
        and applies the decision to the state model.
        """
        from app.agents.decision_policy_agent import DecisionPolicyAgent
        from app.services.state_engine import InterviewStateEngine

        self.logger.info(
            "CentralOrchestrator: Evaluating Decision Policy for session '%s' (turn %d, quota %d)",
            state.session_id, state.current_turn, state.remaining_questions
        )
        decision = DecisionPolicyAgent.decide(state=state, plan=plan)
        self.logger.info(
            "CentralOrchestrator: Decision Policy chosen: %s (Reason: %s)",
            decision.action, decision.reason
        )
        InterviewStateEngine.apply_policy_decision(state, decision)
        return decision

    async def generate_adaptive_question(
        self,
        state: InterviewState,
        decision: Any,
        db: Any = None,
        job_role: Optional[str] = None,
        accommodations: Optional[Dict[str, Any]] = None,
        job_profile_snapshot: Optional[Dict[str, Any]] = None,
    ) -> Any:
        """
        Executes RAG retrieval from MongoDB Atlas `interview_questions` (excluding
        previously asked questions) and dispatches Agent 4 (QuestionGenerationAgent)
        driven by the DecisionPolicyAgent action.
        """
        from app.agents.question_generation_agent import QuestionGenerationAgent
        from app.services.rag_retrieval_service import RAGRetrievalService

        asked_ids = [t.question_id for t in state.turns if t.question_id]
        query_text = f"{state.job_title} {decision.target_topic_name} {decision.target_difficulty}"

        retrieval_service = RAGRetrievalService(db=db)
        retrieved = await retrieval_service.retrieve(
            query_text=query_text,
            limit=3,
            difficulty=decision.target_difficulty,
            job_role=job_role,
            exclude_question_ids=asked_ids,
        )

        return await QuestionGenerationAgent.generate(
            state=state,
            decision=decision,
            retrieved=retrieved,
        )

    async def run_answer_evaluation(
        self,
        question_text: str,
        candidate_answer: str,
        reference_context: Optional[str] = None,
        rubric: Optional[str] = None,
        difficulty: str = "medium",
        topic_name: str = "Core Fundamentals",
    ) -> TurnEvaluation:
        """Runs Agent 5 (Answer Evaluation) with orchestrator resilience and returns TurnEvaluation."""
        from app.agents.evaluation_agent import AnswerEvaluationAgent

        async def agent_task(payload):
            return await AnswerEvaluationAgent.evaluate(**payload)

        async def fallback_task(payload):
            schema = AnswerEvaluationAgent.heuristic_evaluate(**payload)
            return {"evaluation": schema, "source": "heuristic_fallback"}

        payload = {
            "question_text": question_text,
            "candidate_answer": candidate_answer,
            "reference_context": reference_context,
            "rubric": rubric,
            "difficulty": difficulty,
            "topic_name": topic_name,
        }

        result = await self.execute_task_with_resilience(
            task_name="answer_evaluation",
            agent_callable=agent_task,
            state_payload=payload,
            max_retries=1,
            fallback_handler=fallback_task,
        )
        return result["evaluation"].to_turn_evaluation()

    async def run_adaptive_turn_graph(
        self,
        interview_state: InterviewState,
        active_question: Dict[str, Any],
        candidate_answer: str,
        modality: str = "text",
        duration_seconds: Optional[int] = None,
        db: Any = None,
        job_role: Optional[str] = None,
        job_profile_snapshot: Optional[Dict[str, Any]] = None,
        experience_level: Optional[str] = None,
        preferred_difficulty: Optional[str] = None,
        accommodations: Optional[Dict[str, Any]] = None,
    ) -> Dict[str, Any]:
        """Execute a full adaptive interview turn via the compiled LangGraph StateGraph."""
        from app.graph import interview_workflow

        initial_state = {
            "interview_state": interview_state,
            "active_question": active_question,
            "candidate_answer": candidate_answer,
            "modality": modality,
            "duration_seconds": duration_seconds,
            "db": db,
            "job_role": job_role,
            "job_profile_snapshot": job_profile_snapshot,
            "experience_level": experience_level,
            "preferred_difficulty": preferred_difficulty,
            "accommodations": accommodations,
        }
        return await interview_workflow.ainvoke(initial_state)

    async def run_feedback_generation(
        self,
        job_title: str,
        questions: list,
        accessibility_settings: Optional[Dict[str, Any]] = None,
    ) -> Any:
        """Runs Agent 6 (Feedback Agent) with orchestrator resilience and fallback."""
        from app.agents.feedback_agent import FeedbackAgent

        async def agent_task(payload):
            return await FeedbackAgent.generate(**payload)

        async def fallback_task(payload):
            schema = FeedbackAgent.heuristic_feedback(**payload)
            return {"feedback": schema, "source": "heuristic_fallback"}

        payload = {
            "job_title": job_title,
            "questions": questions,
            "accessibility_settings": accessibility_settings,
        }
        result = await self.execute_task_with_resilience(
            task_name="feedback_generation",
            agent_callable=agent_task,
            state_payload=payload,
            max_retries=1,
            fallback_handler=fallback_task,
        )
        return result["feedback"]

    async def run_skill_gap_analysis(
        self,
        job_title: str,
        questions: list,
        feedback: Optional[Dict[str, Any]] = None,
    ) -> Any:
        """Runs Agent 7 (Skill Gap & Learning Agent) with orchestrator resilience and fallback."""
        from app.agents.skill_gap_learning_agent import SkillGapLearningAgent

        async def agent_task(payload):
            return await SkillGapLearningAgent.analyze(**payload)

        async def fallback_task(payload):
            schema = SkillGapLearningAgent.heuristic_analyze(**payload)
            return {"skill_gap_plan": schema, "source": "heuristic_fallback"}

        payload = {
            "job_title": job_title,
            "questions": questions,
            "feedback": feedback,
        }
        result = await self.execute_task_with_resilience(
            task_name="skill_gap_analysis",
            agent_callable=agent_task,
            state_payload=payload,
            max_retries=1,
            fallback_handler=fallback_task,
        )
        return result["skill_gap_plan"]

orchestrator = CentralOrchestrator()
