from datetime import datetime, timezone

import pytest

from app.services.auditor import audit_repository

AS_OF = datetime(2026, 12, 30, tzinfo=timezone.utc)


def repository_data():
    readme = """# Demo Project

## Installation and Setup
Install dependencies and configure environment values before starting.

## Usage
Run the application with the documented command.

## Features
The project provides a reliable workflow for its users.

## Screenshots
See the demo preview below.
"""
    readme += "Additional project documentation. " * 7
    return {
        "name": "Demo",
        "full_name": "owner/demo",
        "description": "A complete sample.",
        "default_branch": "main",
        "stars": 10,
        "forks": 2,
        "open_issues": 1,
        "language": "Python",
        "license": {"name": "MIT License"},
        "pushed_at": "2026-12-01T10:00:00Z",
        "root_contents": [
            {"name": "README.md", "type": "file"},
            {"name": "requirements.txt", "type": "file"},
            {"name": ".env.example", "type": "file"},
            {"name": "Dockerfile", "type": "file"},
        ],
        "readme": readme,
        "setup_files": {
            "requirements.txt": "pytest",
            ".env.example": "APP_ENV=development",
            "Dockerfile": "FROM python:3.13",
        },
        "has_workflows": True,
        "has_tests": True,
    }


def test_complete_repository_receives_full_score():
    result = audit_repository(repository_data(), as_of=AS_OF)

    assert result["total_score"] == 100
    assert result["grade"] == "A"
    assert result["category_scores"] == {
        "documentation": 40,
        "reproducibility": 30,
        "quality_trust": 30,
    }
    assert result["actionable_findings"] == []
    assert len(result["passed_checks"]) == 13
    assert result["repo_metadata"]["full_name"] == "owner/demo"


def test_minimal_repository_receives_no_points():
    minimal = {
        "name": "Bare",
        "full_name": "owner/bare",
        "root_contents": [],
        "readme": None,
        "setup_files": {},
        "has_workflows": False,
        "has_tests": False,
        "license": None,
        "pushed_at": None,
    }

    result = audit_repository(minimal, as_of=AS_OF)

    assert result["total_score"] == 0
    assert result["grade"] == "F"
    assert result["category_scores"] == {
        "documentation": 0,
        "reproducibility": 0,
        "quality_trust": 0,
    }
    assert len(result["actionable_findings"]) == 13


def test_repository_without_readme_loses_documentation_points():
    data = repository_data()
    data["readme"] = None
    data["root_contents"] = [
        item for item in data["root_contents"] if item["name"] != "README.md"
    ]

    result = audit_repository(data, as_of=AS_OF)

    assert result["category_scores"]["documentation"] == 0
    assert result["total_score"] == 60
    assert any(
        finding["title"] == "README is present"
        for finding in result["actionable_findings"]
    )


@pytest.mark.parametrize(
    ("pushed_at", "expected_score"),
    [
        ("2025-12-30T00:00:00Z", 5),
        ("2025-12-29T23:59:59Z", 0),
        ("2027-01-01T00:00:00Z", 0),
        ("not-a-date", 0),
    ],
)
def test_recent_activity_uses_one_year_window(pushed_at, expected_score):
    data = repository_data()
    data["pushed_at"] = pushed_at

    result = audit_repository(data, as_of=AS_OF)

    assert (
        "Repository has activity within the last year" in result["passed_checks"]
    ) is (expected_score == 5)
