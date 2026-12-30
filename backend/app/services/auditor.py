import re
from datetime import datetime, timedelta, timezone
from typing import Any, TypedDict


class ActionableFinding(TypedDict):
    severity: str
    category: str
    title: str
    recommendation: str


class AuditResult(TypedDict):
    total_score: int
    grade: str
    category_scores: dict[str, int]
    passed_checks: list[str]
    actionable_findings: list[ActionableFinding]
    repo_metadata: dict[str, Any]


_README_SECTION_PATTERNS = {
    "installation and setup": re.compile(
        r"\b(install|installation|setup|getting started)\b"
    ),
    "usage": re.compile(r"\b(usage|how to use|using)\b"),
    "features and overview": re.compile(r"\b(features?|overview)\b"),
    "screenshots or demo": re.compile(r"\b(screenshots?|demo|demonstration)\b"),
}
_CATEGORY_WEIGHTS = {
    "documentation": 40,
    "reproducibility": 30,
    "quality_trust": 30,
}


def _file_names(repository: dict[str, Any]) -> set[str]:
    names = {
        item["name"].casefold()
        for item in repository.get("root_contents", [])
        if isinstance(item, dict)
        and item.get("type") == "file"
        and isinstance(item.get("name"), str)
    }
    names.update(
        name.casefold()
        for name in repository.get("setup_files", {})
        if isinstance(name, str)
    )
    return names


def _is_recent_activity(pushed_at: Any, as_of: datetime) -> bool:
    if not isinstance(pushed_at, str):
        return False
    try:
        pushed_time = datetime.fromisoformat(pushed_at.replace("Z", "+00:00"))
    except ValueError:
        return False
    if pushed_time.tzinfo is None:
        pushed_time = pushed_time.replace(tzinfo=timezone.utc)
    age = as_of - pushed_time.astimezone(timezone.utc)
    return timedelta(0) <= age <= timedelta(days=365)


def _grade(score: int) -> str:
    if score >= 90:
        return "A"
    if score >= 80:
        return "B"
    if score >= 70:
        return "C"
    if score >= 60:
        return "D"
    return "F"


def audit_repository(
    repository: dict[str, Any],
    as_of: datetime | None = None,
) -> AuditResult:
    """Score repository onboarding signals deterministically from fetched data."""
    now = as_of or datetime.now(timezone.utc)
    if now.tzinfo is None:
        now = now.replace(tzinfo=timezone.utc)
    now = now.astimezone(timezone.utc)

    readme = repository.get("readme")
    readme = readme if isinstance(readme, str) else ""
    file_names = _file_names(repository)
    readme_exists = bool(readme) or any(
        name.startswith("readme") for name in file_names
    )
    headings = re.findall(
        r"(?m)^\s{0,3}#{1,6}\s+(.+?)\s*#*\s*$",
        readme,
    )
    normalized_headings = [heading.casefold() for heading in headings]
    config_documented = (
        ".env.example" in file_names
        or bool(
            re.search(
                r"\b(configuration|configure|environment variables|\.env)\b",
                readme,
                re.IGNORECASE,
            )
        )
    )
    has_dependencies = bool(
        file_names.intersection({"requirements.txt", "pyproject.toml", "package.json"})
    )
    has_dev_tools = bool(
        file_names.intersection({"dockerfile", "docker-compose.yml", "makefile"})
    )
    has_license = repository.get("license") is not None or bool(
        file_names.intersection({"license", "license.md", "license.txt", "copying"})
    )
    pushed_at = repository.get("pushed_at")
    activity_is_recent = _is_recent_activity(pushed_at, now)

    category_scores = {category: 0 for category in _CATEGORY_WEIGHTS}
    passed_checks: list[str] = []
    actionable_findings: list[ActionableFinding] = []

    def check(
        passed: bool,
        category: str,
        title: str,
        points: int,
        recommendation: str,
        severity: str = "medium",
    ) -> None:
        if passed:
            category_scores[category] += points
            passed_checks.append(title)
        else:
            actionable_findings.append(
                {
                    "severity": severity,
                    "category": category,
                    "title": title,
                    "recommendation": recommendation,
                }
            )

    check(
        readme_exists,
        "documentation",
        "README is present",
        10,
        "Add a README.md describing the repository and how to get started.",
        "high",
    )
    check(
        len(readme) > 300,
        "documentation",
        "README has more than 300 characters",
        10,
        "Expand the README with enough context for a new contributor to understand the project.",
    )
    check(
        any(_README_SECTION_PATTERNS["installation and setup"].search(h) for h in normalized_headings),
        "documentation",
        "README documents installation and setup",
        5,
        "Add an Installation or Setup section with prerequisites and setup steps.",
    )
    check(
        any(_README_SECTION_PATTERNS["usage"].search(h) for h in normalized_headings),
        "documentation",
        "README documents usage",
        5,
        "Add a Usage section with a basic command or example.",
    )
    check(
        any(_README_SECTION_PATTERNS["features and overview"].search(h) for h in normalized_headings),
        "documentation",
        "README describes features or project overview",
        5,
        "Add a Features or Overview section explaining what the project does.",
    )
    check(
        any(_README_SECTION_PATTERNS["screenshots or demo"].search(h) for h in normalized_headings),
        "documentation",
        "README includes screenshots or a demo section",
        5,
        "Add screenshots or a demo link so users can preview the project.",
        "low",
    )
    check(
        has_dependencies,
        "reproducibility",
        "Dependency manifest is present",
        15,
        "Add requirements.txt, pyproject.toml, or package.json to declare dependencies.",
    )
    check(
        config_documented,
        "reproducibility",
        "Environment configuration is documented",
        8,
        "Add an .env.example file or document required configuration values.",
    )
    check(
        has_dev_tools,
        "reproducibility",
        "Development or container tooling is present",
        7,
        "Add a Dockerfile, docker-compose.yml, or Makefile with repeatable development steps.",
    )
    check(
        has_license,
        "quality_trust",
        "License is present",
        10,
        "Add a LICENSE file or select a license in the repository metadata.",
        "high",
    )
    check(
        repository.get("has_workflows") is True,
        "quality_trust",
        "GitHub Actions workflows are present",
        8,
        "Add a workflow under .github/workflows for automated checks.",
    )
    check(
        repository.get("has_tests") is True,
        "quality_trust",
        "Tests directory is present",
        7,
        "Add a tests/ directory with automated checks for core behavior.",
    )
    check(
        activity_is_recent,
        "quality_trust",
        "Repository has activity within the last year",
        5,
        "Review and update the repository; recent maintenance helps users assess project health.",
        "low",
    )

    total_score = sum(category_scores.values())
    return {
        "total_score": total_score,
        "grade": _grade(total_score),
        "category_scores": category_scores,
        "passed_checks": passed_checks,
        "actionable_findings": actionable_findings,
        "repo_metadata": {
            key: repository.get(key)
            for key in (
                "name",
                "full_name",
                "description",
                "default_branch",
                "stars",
                "forks",
                "open_issues",
                "language",
                "license",
                "pushed_at",
            )
        },
    }
