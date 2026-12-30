import base64
from unittest.mock import Mock

import httpx
import pytest

from app.core.config import settings
from app.services import github_fetcher
from app.services.github_fetcher import (
    GitHubFetchTimeoutError,
    GitHubFetcherError,
    GitHubRateLimitError,
    GitHubRepositoryNotFoundError,
    fetch_github_repo_data,
)


@pytest.fixture
def repository_metadata():
    return {
        "name": "Hello-World",
        "full_name": "octocat/Hello-World",
        "description": "A test repository",
        "default_branch": "main",
        "stargazers_count": 123,
        "forks_count": 45,
        "open_issues_count": 6,
        "language": "Python",
        "license": {"key": "mit", "name": "MIT License"},
        "pushed_at": "2026-12-01T10:00:00Z",
    }


def make_response(status_code=200, json_data=None, text="", content_type="application/json"):
    response = Mock()
    response.status_code = status_code
    response.is_error = status_code >= 400
    response.headers = {"content-type": content_type}
    response.text = text
    response.json.return_value = json_data
    return response


def test_fetch_repo_data_returns_metadata_and_contents(
    monkeypatch, repository_metadata
):
    setup_names = (
        "requirements.txt",
        "pyproject.toml",
        "package.json",
        ".env.example",
        "Dockerfile",
        "docker-compose.yml",
        "Makefile",
    )
    root_contents = [
        {"name": "README.md", "path": "README.md", "type": "file"},
        *[
            {"name": name, "path": name, "type": "file"}
            for name in setup_names
        ],
        {"name": ".github", "path": ".github", "type": "dir"},
        {"name": "tests", "path": "tests", "type": "dir"},
    ]
    readme_text = "# Hello World"
    setup_text = "sample configuration"
    encoded_readme = base64.b64encode(readme_text.encode()).decode()
    calls = []

    def fake_get(url, headers, timeout):
        calls.append((url, headers, timeout))
        if url.endswith("/repos/octocat/Hello-World"):
            return make_response(json_data=repository_metadata)
        if url.endswith("/repos/octocat/Hello-World/contents"):
            return make_response(json_data=root_contents)
        if url.endswith("/contents/README.md"):
            return make_response(
                json_data={"content": encoded_readme, "encoding": "base64"}
            )
        if "/contents/.github/workflows" in url or "/contents/tests" in url:
            return make_response(json_data=[])
        if any(url.endswith(f"/contents/{name}") for name in setup_names):
            return make_response(
                text=setup_text,
                content_type="application/vnd.github.raw+json",
            )
        raise AssertionError(f"Unexpected GitHub URL: {url}")

    monkeypatch.setattr(settings, "GITHUB_TOKEN", "test-token")
    monkeypatch.setattr(github_fetcher.httpx, "get", fake_get)

    result = fetch_github_repo_data("octocat", "Hello-World")

    assert result["name"] == "Hello-World"
    assert result["full_name"] == "octocat/Hello-World"
    assert result["description"] == "A test repository"
    assert result["default_branch"] == "main"
    assert result["stars"] == 123
    assert result["forks"] == 45
    assert result["open_issues"] == 6
    assert result["language"] == "Python"
    assert result["license"] == repository_metadata["license"]
    assert result["pushed_at"] == repository_metadata["pushed_at"]
    assert result["root_contents"] == root_contents
    assert result["readme"] == readme_text
    assert result["setup_files"] == {
        name: setup_text for name in setup_names
    }
    assert result["has_workflows"] is True
    assert result["has_tests"] is True
    assert all(call[1]["Authorization"] == "Bearer test-token" for call in calls)
    assert all(call[2] == 10.0 for call in calls)


def test_fetch_repo_data_omits_absent_optional_files(monkeypatch, repository_metadata):
    responses = [
        make_response(json_data=repository_metadata),
        make_response(json_data=[]),
    ]
    request = Mock(side_effect=responses)
    monkeypatch.setattr(github_fetcher.httpx, "get", request)

    result = fetch_github_repo_data("octocat", "Hello-World")

    assert result["readme"] is None
    assert result["setup_files"] == {}
    assert result["has_workflows"] is False
    assert result["has_tests"] is False
    assert request.call_count == 2
    assert "Authorization" not in request.call_args.kwargs["headers"]


@pytest.mark.parametrize(
    ("status_code", "expected_error"),
    [
        (404, GitHubRepositoryNotFoundError),
        (403, GitHubRateLimitError),
        (429, GitHubRateLimitError),
    ],
)
def test_fetch_repo_data_handles_github_status_errors(
    monkeypatch, status_code, expected_error
):
    monkeypatch.setattr(
        github_fetcher.httpx,
        "get",
        Mock(return_value=make_response(status_code=status_code)),
    )

    with pytest.raises(expected_error):
        fetch_github_repo_data("octocat", "Hello-World")


def test_fetch_repo_data_handles_network_timeout(monkeypatch):
    request = Mock(side_effect=httpx.TimeoutException("timed out"))
    monkeypatch.setattr(github_fetcher.httpx, "get", request)

    with pytest.raises(GitHubFetchTimeoutError, match="timed out"):
        fetch_github_repo_data("octocat", "Hello-World")

    assert "Authorization" not in request.call_args.kwargs["headers"]


def test_fetch_repo_data_rejects_path_segments(monkeypatch):
    request = Mock()
    monkeypatch.setattr(github_fetcher.httpx, "get", request)

    with pytest.raises(ValueError, match="single path segments"):
        fetch_github_repo_data("octocat/other", "Hello-World")

    request.assert_not_called()


def test_fetch_repo_data_rejects_invalid_metadata(monkeypatch):
    responses = [
        make_response(
            json_data={
                "name": "repo",
                "full_name": "owner/repo",
                "default_branch": "main",
                "stargazers_count": "not-an-int",
                "forks_count": 0,
                "open_issues_count": 0,
            }
        )
    ]
    monkeypatch.setattr(
        github_fetcher.httpx,
        "get",
        Mock(side_effect=responses),
    )

    with pytest.raises(GitHubFetcherError, match="invalid repository metadata"):
        fetch_github_repo_data("octocat", "Hello-World")
