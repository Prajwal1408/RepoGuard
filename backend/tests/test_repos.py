from unittest.mock import Mock

import httpx
import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, func
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app.api import repos as repos_api
from app.db.base import Base
from app.db.session import get_db
from app.main import app
from app.models.repository import Repository
from app.services import github_client
from app.services.github_client import (
    GitHubClientError,
    GitHubRateLimitExceeded,
    GitHubRepositoryNotFound,
)


@pytest.fixture
def client():
    engine = create_engine(
        "sqlite://",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    Base.metadata.create_all(bind=engine)
    test_session = sessionmaker(autocommit=False, autoflush=False, bind=engine)

    def override_get_db():
        db = test_session()
        try:
            yield db
        finally:
            db.close()

    app.dependency_overrides[get_db] = override_get_db
    try:
        yield TestClient(app)
    finally:
        app.dependency_overrides.pop(get_db, None)
        Base.metadata.drop_all(bind=engine)
        engine.dispose()


@pytest.fixture
def metadata():
    return {
        "full_name": "octocat/Hello-World",
        "description": "A test repository",
        "default_branch": "main",
        "stargazers_count": 123,
        "language": "Python",
        "html_url": "https://github.com/octocat/Hello-World",
    }


def test_fetch_github_repo_metadata_returns_selected_fields(monkeypatch, metadata):
    response = Mock(status_code=200, is_error=False)
    response.json.return_value = metadata
    request = Mock(return_value=response)
    monkeypatch.setattr(github_client.httpx, "get", request)

    result = github_client.fetch_github_repo_metadata("octocat", "Hello-World")

    assert result == metadata
    request.assert_called_once_with(
        "https://api.github.com/repos/octocat/Hello-World",
        headers={"Accept": "application/vnd.github+json"},
        timeout=10.0,
    )


@pytest.mark.parametrize(
    ("status_code", "expected_error"),
    [
        (404, GitHubRepositoryNotFound),
        (403, GitHubRateLimitExceeded),
        (500, GitHubClientError),
    ],
)
def test_fetch_github_repo_metadata_handles_api_errors(
    monkeypatch, status_code, expected_error
):
    response = Mock(status_code=status_code, is_error=status_code >= 400)
    monkeypatch.setattr(github_client.httpx, "get", Mock(return_value=response))

    with pytest.raises(expected_error):
        github_client.fetch_github_repo_metadata("octocat", "missing")


def test_fetch_github_repo_metadata_handles_request_errors(monkeypatch):
    monkeypatch.setattr(
        github_client.httpx,
        "get",
        Mock(side_effect=httpx.TimeoutException("timed out")),
    )

    with pytest.raises(GitHubClientError, match="Could not reach"):
        github_client.fetch_github_repo_metadata("octocat", "repo")


def test_post_repo_rejects_invalid_url_without_fetching(client, monkeypatch):
    fetch = Mock()
    monkeypatch.setattr(repos_api, "fetch_github_repo_metadata", fetch)

    response = client.post(
        "/api/v1/repos",
        json={"url": "http://github.com/octocat/Hello-World"},
    )

    assert response.status_code == 400
    assert response.json()["detail"]
    fetch.assert_not_called()


def test_post_repo_fetches_and_persists_metadata(
    client, monkeypatch, metadata
):
    fetch = Mock(return_value=metadata)
    monkeypatch.setattr(repos_api, "fetch_github_repo_metadata", fetch)

    response = client.post(
        "/api/v1/repos",
        json={"url": "https://github.com/octocat/Hello-World"},
    )

    assert response.status_code == 200
    body = response.json()
    assert body["id"] > 0
    assert body["url"] == metadata["html_url"]
    assert body["full_name"] == metadata["full_name"]
    assert body["description"] == metadata["description"]
    assert body["default_branch"] == metadata["default_branch"]
    assert body["stargazers_count"] == metadata["stargazers_count"]
    assert body["language"] == metadata["language"]
    assert body["html_url"] == metadata["html_url"]
    fetch.assert_called_once_with("octocat", "Hello-World")

    db_generator = client.app.dependency_overrides[get_db]()
    db = next(db_generator)
    try:
        assert db.query(func.count(Repository.id)).scalar() == 1
    finally:
        db_generator.close()


def test_post_repo_returns_existing_repository_row(client, monkeypatch, metadata):
    monkeypatch.setattr(
        repos_api,
        "fetch_github_repo_metadata",
        Mock(return_value=metadata),
    )
    first = client.post(
        "/api/v1/repos",
        json={"url": "https://github.com/octocat/Hello-World"},
    ).json()
    second = client.post(
        "/api/v1/repos",
        json={"url": "https://github.com/octocat/Hello-World.git"},
    ).json()

    assert second["id"] == first["id"]
    db_generator = client.app.dependency_overrides[get_db]()
    db = next(db_generator)
    try:
        assert db.query(func.count(Repository.id)).scalar() == 1
    finally:
        db_generator.close()


@pytest.mark.parametrize(
    ("error", "status_code", "detail"),
    [
        (GitHubRepositoryNotFound("GitHub repository was not found"), 404, "not found"),
        (
            GitHubRateLimitExceeded("GitHub API rate limit exceeded; try again later"),
            502,
            "rate limit",
        ),
        (GitHubClientError("GitHub API request failed"), 502, "GitHub API"),
    ],
)
def test_post_repo_maps_github_errors(
    client, monkeypatch, error, status_code, detail
):
    monkeypatch.setattr(
        repos_api,
        "fetch_github_repo_metadata",
        Mock(side_effect=error),
    )

    response = client.post(
        "/api/v1/repos",
        json={"url": "https://github.com/octocat/Hello-World"},
    )

    assert response.status_code == status_code
    assert detail in response.json()["detail"]
