import json
import pytest
from types import SimpleNamespace
from unittest.mock import patch, MagicMock
from fastapi import HTTPException
from app.core.config import settings
from app.agents.candidate_job_analysis_agent import CandidateJobAnalysisAgent


def _mock_genai_response(payload: dict):
    mock_resp = SimpleNamespace(text=json.dumps(payload))
    mock_client = MagicMock()
    mock_client.models.generate_content.return_value = mock_resp
    return mock_client


def test_empty_document_rejected_without_llm():
    res = CandidateJobAnalysisAgent.classify_resume_document("short")
    assert res.is_resume is False
    assert res.validation_status == "rejected"
    assert res.document_type == "empty_or_unreadable"


def test_high_confidence_resume_accepted(monkeypatch):
    monkeypatch.setattr(settings, "LLM_API_KEY", "test-key")
    mock_client = _mock_genai_response({
        "is_resume": True,
        "document_type": "resume",
        "primary_purpose": "Present an individual candidate's qualifications and experience",
        "is_individual_candidate_profile": True,
        "confidence": 0.96,
        "reason": "Structured candidate CV presenting education, projects, and skills.",
    })
    with patch("google.genai.Client", return_value=mock_client):
        res = CandidateJobAnalysisAgent.classify_resume_document("Alex Smith\nEducation: B.Tech CS\nProjects: FastAPI API\nSkills: Python, React")
    assert res.is_resume is True
    assert res.validation_status == "accepted"


def test_sage_group_project_submission_rejected(monkeypatch):
    monkeypatch.setattr(settings, "LLM_API_KEY", "test-key")
    mock_client = _mock_genai_response({
        "is_resume": False,
        "document_type": "group_project_submission",
        "primary_purpose": "Submit a group academic ML project proposal and architecture",
        "is_individual_candidate_profile": False,
        "confidence": 0.98,
        "reason": "Lists batch number, four students, project guide, abstract, and methodology.",
    })
    sage_text = (
        "SAGE: Smart Agriculture System Using RFTransformer for Soil Fertility Prediction "
        "and GRU-Based Intelligent Irrigation\n"
        "Batch No: 12 | Students: A, B, C, D | Guide: Dr. X\n"
        "Abstract: This machine learning and IoT system predicts soil fertility."
    )
    with patch("google.genai.Client", return_value=mock_client):
        res = CandidateJobAnalysisAgent.classify_resume_document(sage_text)
    assert res.is_resume is False
    assert res.validation_status == "rejected"


def test_conflicting_signals_never_accepted(monkeypatch):
    monkeypatch.setattr(settings, "LLM_API_KEY", "test-key")
    mock_client = _mock_genai_response({
        "is_resume": True,
        "document_type": "project_report",
        "primary_purpose": "Describe a machine learning system",
        "is_individual_candidate_profile": False,
        "confidence": 0.85,
        "reason": "Mentions ML skills but is a project report.",
    })
    with patch("google.genai.Client", return_value=mock_client):
        res = CandidateJobAnalysisAgent.classify_resume_document("Project report describing ML pipeline and Python code.")
    assert res.is_resume is False
    assert res.validation_status == "rejected"


def test_non_resume_technical_report_rejected(monkeypatch):
    monkeypatch.setattr(settings, "LLM_API_KEY", "test-key")
    mock_client = _mock_genai_response({
        "is_resume": False,
        "document_type": "technical_report",
        "confidence": 0.94,
        "reason": "Describes methodology and architecture of a system rather than a candidate profile.",
    })
    with patch("google.genai.Client", return_value=mock_client):
        res = CandidateJobAnalysisAgent.classify_resume_document("Abstract: This technical report analyzes Python, cybersecurity, and ML pipelines.")
    assert res.is_resume is False
    assert res.validation_status == "rejected"


def test_low_confidence_document_uncertain(monkeypatch):
    monkeypatch.setattr(settings, "LLM_API_KEY", "test-key")
    mock_client = _mock_genai_response({
        "is_resume": True,
        "document_type": "ambiguous_document",
        "is_individual_candidate_profile": True,
        "confidence": 0.48,
        "reason": "Contains partial profile details but lacks clear resume structure.",
    })
    with patch("google.genai.Client", return_value=mock_client):
        res = CandidateJobAnalysisAgent.classify_resume_document("Notes about Python projects and some coursework without clear headings.")
    assert res.validation_status == "uncertain"


def test_missing_api_key_returns_503(monkeypatch):
    monkeypatch.setattr(settings, "LLM_API_KEY", "")
    monkeypatch.delenv("GEMINI_API_KEY", raising=False)
    with pytest.raises(HTTPException) as exc:
        CandidateJobAnalysisAgent.classify_resume_document("Alex Smith - Software Engineer with Python and React experience.")
    assert exc.value.status_code == 503


def test_gemini_failure_returns_503(monkeypatch):
    monkeypatch.setattr(settings, "LLM_API_KEY", "test-key")
    mock_client = MagicMock()
    mock_client.models.generate_content.side_effect = RuntimeError("quota exceeded")
    with patch("google.genai.Client", return_value=mock_client):
        with pytest.raises(HTTPException) as exc:
            CandidateJobAnalysisAgent.classify_resume_document("Alex Smith - Software Engineer with Python and React experience.")
    assert exc.value.status_code == 503
