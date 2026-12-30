import json
import logging
from typing import Any, TypedDict

import httpx

from app.core.config import settings

logger = logging.getLogger(__name__)
CHAT_COMPLETIONS_URL = "https://api.openai.com/v1/chat/completions"


class LLMReview(TypedDict):
    executive_summary: str
    prioritized_fixes: list[str]


_SEVERITY_ORDER = {"critical": 0, "high": 1, "medium": 2, "low": 3}


def _deterministic_review(audit_result: dict[str, Any]) -> LLMReview:
    metadata = audit_result.get("repo_metadata", {})
    full_name = metadata.get("full_name") or metadata.get("name") or "This repository"
    score = audit_result.get("total_score", 0)
    grade = audit_result.get("grade", "F")
    findings = audit_result.get("actionable_findings", [])
    findings = [
        finding
        for finding in findings
        if isinstance(finding, dict)
        and isinstance(finding.get("title"), str)
        and isinstance(finding.get("recommendation"), str)
    ]
    ordered_findings = sorted(
        enumerate(findings),
        key=lambda item: (
            _SEVERITY_ORDER.get(item[1].get("severity", "medium"), 2),
            item[0],
        ),
    )

    if ordered_findings:
        top_titles = [item[1]["title"] for item in ordered_findings[:3]]
        summary = (
            f"{full_name} scored {score}/100 (grade {grade}). "
            f"Key onboarding gaps include: {', '.join(top_titles)}."
        )
    else:
        summary = (
            f"{full_name} scored {score}/100 (grade {grade}), "
            "with no actionable onboarding gaps identified."
        )

    fixes = [
        f"{finding['title']}: {finding['recommendation']}"
        for _, finding in ordered_findings[:3]
    ]
    return {
        "executive_summary": summary,
        "prioritized_fixes": fixes,
    }


def review_audit(audit_result: dict[str, Any]) -> LLMReview:
    """Return an LLM review when configured, otherwise a deterministic fallback."""
    if not settings.LLM_API_KEY:
        return _deterministic_review(audit_result)

    request_body = {
        "model": settings.LLM_MODEL,
        "messages": [
            {
                "role": "system",
                "content": (
                    "Review this deterministic repository audit. Return a JSON object "
                    'with "executive_summary" (2-3 concise sentences) and '
                    '"prioritized_fixes" (exactly 3 concise, ordered onboarding fixes). '
                    "Base every recommendation on the supplied audit findings."
                ),
            },
            {
                "role": "user",
                "content": json.dumps(audit_result, ensure_ascii=False),
            },
        ],
        "response_format": {"type": "json_object"},
    }
    try:
        response = httpx.post(
            CHAT_COMPLETIONS_URL,
            headers={
                "Authorization": f"Bearer {settings.LLM_API_KEY}",
                "Content-Type": "application/json",
            },
            json=request_body,
            timeout=15.0,
        )
        response.raise_for_status()
        content = response.json()["choices"][0]["message"]["content"]
        review = json.loads(content)
        summary = review.get("executive_summary")
        fixes = review.get("prioritized_fixes")
        if (
            not isinstance(summary, str)
            or not summary.strip()
            or not isinstance(fixes, list)
            or len(fixes) != 3
            or any(not isinstance(fix, str) or not fix.strip() for fix in fixes)
        ):
            raise ValueError("LLM returned an invalid review")
        return {
            "executive_summary": summary.strip(),
            "prioritized_fixes": [fix.strip() for fix in fixes],
        }
    except (
        httpx.HTTPError,
        ValueError,
        KeyError,
        IndexError,
        TypeError,
        AttributeError,
    ) as exc:
        logger.warning("LLM review failed; using deterministic fallback: %s", exc)
        return _deterministic_review(audit_result)
