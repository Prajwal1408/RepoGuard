import json
from unittest.mock import Mock

import httpx
import pytest

from app.core.config import settings
from app.services import llm_reviewer
from app.services.llm_reviewer import review_audit


@pytest.fixture
def audit_result():
    return {
        "total_score": 62,
        "grade": "D",
        "repo_metadata": {"full_name": "octocat/Hello-World"},
        "actionable_findings": [
            {
                "severity": "low",
                "category": "documentation",
                "title": "Add a demo",
                "recommendation": "Add screenshots or a demo link.",
            },
            {
                "severity": "high",
                "category": "quality_trust",
                "title": "Add a license",
                "recommendation": "Add a LICENSE file.",
            },
            {
                "severity": "medium",
                "category": "reproducibility",
                "title": "Add a dependency manifest",
                "recommendation": "Add requirements.txt or pyproject.toml.",
            },
        ],
    }


def test_missing_api_key_returns_deterministic_fallback(
    monkeypatch, audit_result
):
    request = Mock()
    monkeypatch.setattr(settings, "LLM_API_KEY", None)
    monkeypatch.setattr(llm_reviewer.httpx, "post", request)

    first = review_audit(audit_result)
    second = review_audit(audit_result)

    assert first == second
    assert "octocat/Hello-World scored 62/100 (grade D)" in first["executive_summary"]
    assert "Add a license" in first["executive_summary"]
    assert len(first["prioritized_fixes"]) == 3
    assert first["prioritized_fixes"][0].startswith("Add a license:")
    request.assert_not_called()


def test_llm_timeout_returns_deterministic_fallback(monkeypatch, audit_result):
    monkeypatch.setattr(settings, "LLM_API_KEY", "test-token")
    monkeypatch.setattr(settings, "LLM_MODEL", "test-model")
    monkeypatch.setattr(
        llm_reviewer.httpx,
        "post",
        Mock(side_effect=httpx.TimeoutException("timed out")),
    )

    result = review_audit(audit_result)

    assert "octocat/Hello-World scored 62/100" in result["executive_summary"]
    assert len(result["prioritized_fixes"]) == 3


def test_configured_llm_returns_summary_and_three_fixes(
    monkeypatch, audit_result
):
    review = {
        "executive_summary": "The project is usable but needs clearer onboarding.",
        "prioritized_fixes": ["Fix 1", "Fix 2", "Fix 3"],
    }
    response = Mock()
    response.json.return_value = {
        "choices": [{"message": {"content": json.dumps(review)}}]
    }
    request = Mock(return_value=response)
    monkeypatch.setattr(settings, "LLM_API_KEY", "test-token")
    monkeypatch.setattr(settings, "LLM_MODEL", "test-model")
    monkeypatch.setattr(llm_reviewer.httpx, "post", request)

    result = review_audit(audit_result)

    assert result == review
    request.assert_called_once()
    assert request.call_args.kwargs["headers"]["Authorization"] == "Bearer test-token"
    assert request.call_args.kwargs["json"]["model"] == "test-model"
