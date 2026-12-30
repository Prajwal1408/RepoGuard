import base64
import binascii
from typing import Any, TypedDict
from urllib.parse import quote

import httpx

from app.core.config import settings

GITHUB_API_URL = "https://api.github.com"
SETUP_FILES = (
    "requirements.txt",
    "pyproject.toml",
    "package.json",
    ".env.example",
    "Dockerfile",
    "docker-compose.yml",
    "Makefile",
)


class GitHubRepositoryData(TypedDict):
    name: str
    full_name: str
    description: str | None
    default_branch: str
    stars: int
    forks: int
    open_issues: int
    language: str | None
    license: dict[str, Any] | None
    pushed_at: str | None
    root_contents: list[dict[str, Any]]
    readme: str | None
    setup_files: dict[str, str]
    has_workflows: bool
    has_tests: bool


class GitHubFetcherError(Exception):
    """Base error for GitHub repository fetch failures."""


class GitHubRepositoryNotFoundError(GitHubFetcherError):
    """Raised when the requested repository or its root listing is missing."""


class GitHubRateLimitError(GitHubFetcherError):
    """Raised when GitHub rejects a request due to rate limiting."""


class GitHubFetchTimeoutError(GitHubFetcherError):
    """Raised when a GitHub API request times out."""


def _request(
    path: str,
    *,
    accept: str = "application/vnd.github+json",
    missing_ok: bool = False,
) -> httpx.Response | None:
    headers = {
        "Accept": accept,
        "X-GitHub-Api-Version": "2022-11-28",
    }
    if settings.GITHUB_TOKEN:
        headers["Authorization"] = f"Bearer {settings.GITHUB_TOKEN}"

    try:
        response = httpx.get(
            f"{GITHUB_API_URL}/{path}",
            headers=headers,
            timeout=10.0,
        )
    except httpx.TimeoutException as exc:
        raise GitHubFetchTimeoutError("GitHub API request timed out") from exc
    except httpx.HTTPError as exc:
        raise GitHubFetcherError("Could not reach the GitHub API") from exc

    if response.status_code == 404:
        if missing_ok:
            return None
        raise GitHubRepositoryNotFoundError("GitHub repository was not found")
    if response.status_code in {403, 429}:
        raise GitHubRateLimitError("GitHub API rate limit exceeded; try again later")
    if response.is_error:
        raise GitHubFetcherError(
            f"GitHub API request failed with status {response.status_code}"
        )
    return response


def _json_body(response: httpx.Response) -> Any:
    try:
        return response.json()
    except ValueError as exc:
        raise GitHubFetcherError("GitHub API returned invalid JSON") from exc


def _read_file(path: str) -> str | None:
    response = _request(
        path,
        accept="application/vnd.github.raw+json",
        missing_ok=True,
    )
    if response is None:
        return None

    content_type = response.headers.get("content-type", "").lower()
    if "json" not in content_type or "github.raw" in content_type:
        return response.text

    body = _json_body(response)
    if not isinstance(body, dict) or not isinstance(body.get("content"), str):
        raise GitHubFetcherError("GitHub API returned invalid file content")

    content = body["content"]
    if body.get("encoding") == "base64":
        try:
            encoded_content = "".join(content.split())
            return base64.b64decode(encoded_content, validate=True).decode("utf-8")
        except (binascii.Error, UnicodeDecodeError) as exc:
            raise GitHubFetcherError("GitHub API returned invalid base64 file content") from exc
    if body.get("encoding") in {"utf-8", "utf8"}:
        return content
    raise GitHubFetcherError("GitHub API returned an unsupported file encoding")


def _validate_metadata(data: Any) -> dict[str, Any]:
    if not isinstance(data, dict):
        raise GitHubFetcherError("GitHub API returned invalid repository metadata")

    string_fields = ("name", "full_name", "default_branch")
    if any(not isinstance(data.get(field), str) for field in string_fields):
        raise GitHubFetcherError("GitHub API returned invalid repository metadata")
    count_fields = ("stargazers_count", "forks_count", "open_issues_count")
    if any(type(data.get(field)) is not int for field in count_fields):
        raise GitHubFetcherError("GitHub API returned invalid repository metadata")
    if data.get("description") is not None and not isinstance(data["description"], str):
        raise GitHubFetcherError("GitHub API returned invalid repository metadata")
    if data.get("language") is not None and not isinstance(data["language"], str):
        raise GitHubFetcherError("GitHub API returned invalid repository metadata")
    if data.get("license") is not None and not isinstance(data["license"], dict):
        raise GitHubFetcherError("GitHub API returned invalid repository metadata")
    if data.get("pushed_at") is not None and not isinstance(data["pushed_at"], str):
        raise GitHubFetcherError("GitHub API returned invalid repository metadata")

    return {
        "name": data["name"],
        "full_name": data["full_name"],
        "description": data.get("description"),
        "default_branch": data["default_branch"],
        "stars": data["stargazers_count"],
        "forks": data["forks_count"],
        "open_issues": data["open_issues_count"],
        "language": data.get("language"),
        "license": data.get("license"),
        "pushed_at": data.get("pushed_at"),
    }


def fetch_github_repo_data(owner: str, repo: str) -> GitHubRepositoryData:
    if (
        not isinstance(owner, str)
        or not isinstance(repo, str)
        or not owner
        or not repo
        or owner in {".", ".."}
        or repo in {".", ".."}
        or any(char in owner or char in repo for char in ("/", "\\", "\x00"))
    ):
        raise ValueError("Owner and repository must be valid single path segments")

    repository_path = f"repos/{quote(owner, safe='')}/{quote(repo, safe='')}"
    metadata_response = _request(repository_path)
    assert metadata_response is not None
    metadata = _validate_metadata(_json_body(metadata_response))

    root_response = _request(f"{repository_path}/contents")
    assert root_response is not None
    root_contents = _json_body(root_response)
    if not isinstance(root_contents, list) or any(
        not isinstance(item, dict) for item in root_contents
    ):
        raise GitHubFetcherError("GitHub API returned an invalid root directory listing")

    file_names = {
        item.get("name")
        for item in root_contents
        if item.get("type") == "file" and isinstance(item.get("name"), str)
    }
    readme = (
        _read_file(f"{repository_path}/contents/README.md")
        if "README.md" in file_names
        else None
    )
    setup_files: dict[str, str] = {}
    for filename in SETUP_FILES:
        if filename in file_names:
            content = _read_file(f"{repository_path}/contents/{quote(filename, safe='')}")
            if content is not None:
                setup_files[filename] = content

    directory_names = {
        item.get("name")
        for item in root_contents
        if item.get("type") == "dir" and isinstance(item.get("name"), str)
    }
    has_workflows = False
    if ".github" in directory_names:
        workflows = _request(
            f"{repository_path}/contents/.github/workflows",
            missing_ok=True,
        )
        has_workflows = workflows is not None
    has_tests = False
    if "tests" in directory_names:
        tests = _request(
            f"{repository_path}/contents/tests",
            missing_ok=True,
        )
        has_tests = tests is not None

    return {
        **metadata,
        "root_contents": root_contents,
        "readme": readme,
        "setup_files": setup_files,
        "has_workflows": has_workflows,
        "has_tests": has_tests,
    }
