from typing import TypedDict

import httpx


class GitHubRepositoryMetadata(TypedDict):
    full_name: str
    description: str | None
    default_branch: str
    stargazers_count: int
    language: str | None
    html_url: str


class GitHubClientError(Exception):
    """Base error for GitHub API failures."""


class GitHubRepositoryNotFound(GitHubClientError):
    """Raised when GitHub does not have the requested repository."""


class GitHubRateLimitExceeded(GitHubClientError):
    """Raised when GitHub rejects the request due to API rate limiting."""


def fetch_github_repo_metadata(owner: str, repo: str) -> GitHubRepositoryMetadata:
    url = f"https://api.github.com/repos/{owner}/{repo}"
    try:
        response = httpx.get(
            url,
            headers={"Accept": "application/vnd.github+json"},
            timeout=10.0,
        )
    except httpx.HTTPError as exc:
        raise GitHubClientError("Could not reach the GitHub API") from exc

    if response.status_code == 404:
        raise GitHubRepositoryNotFound("GitHub repository was not found")
    if response.status_code == 403:
        raise GitHubRateLimitExceeded("GitHub API rate limit exceeded; try again later")
    if response.is_error:
        raise GitHubClientError("GitHub API request failed")

    try:
        data = response.json()
    except ValueError as exc:
        raise GitHubClientError("GitHub API returned invalid repository data") from exc

    if not isinstance(data, dict):
        raise GitHubClientError("GitHub API returned invalid repository data")

    full_name = data.get("full_name")
    description = data.get("description")
    default_branch = data.get("default_branch")
    stargazers_count = data.get("stargazers_count")
    language = data.get("language")
    html_url = data.get("html_url")
    if (
        not isinstance(full_name, str)
        or (description is not None and not isinstance(description, str))
        or not isinstance(default_branch, str)
        or type(stargazers_count) is not int
        or (language is not None and not isinstance(language, str))
        or not isinstance(html_url, str)
    ):
        raise GitHubClientError("GitHub API returned invalid repository data")

    return {
        "full_name": full_name,
        "description": description,
        "default_branch": default_branch,
        "stargazers_count": stargazers_count,
        "language": language,
        "html_url": html_url,
    }
