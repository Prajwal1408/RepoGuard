from unittest.mock import Mock

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, func
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app.api import analyses as analyses_api
from app.core.config import settings
from app.db.base import Base
from app.db.session import get_db
from app.main import app
from app.models.repository import Analysis, Repository


@pytest.fixture
def client(monkeypatch):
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
    monkeypatch.setattr(analyses_api, "SessionLocal", test_session)
    monkeypatch.setattr(settings, "LLM_API_KEY", None)
    try:
        yield TestClient(app)
    finally:
        app.dependency_overrides.pop(get_db, None)
        Base.metadata.drop_all(bind=engine)
        engine.dispose()


@pytest.fixture
def repository_data():
    return {
        "name": "Hello-World",
        "full_name": "octocat/Hello-World",
        "description": "Sample repository",
        "default_branch": "main",
        "stars": 12,
        "forks": 2,
        "open_issues": 1,
        "language": "Python",
        "license": {"name": "MIT License"},
        "pushed_at": "2026-12-01T10:00:00Z",
        "root_contents": [],
        "readme": None,
        "setup_files": {},
        "has_workflows": False,
        "has_tests": False,
    }


def test_analysis_returns_pending_then_completes(client, monkeypatch, repository_data):
    fetch = Mock(return_value=repository_data)
    monkeypatch.setattr(analyses_api, "fetch_github_repo_data", fetch)

    created = client.post(
        "/api/v1/analyses",
        json={"url": "https://github.com/octocat/Hello-World"},
    )

    assert created.status_code == 202
    created_data = created.json()
    assert created_data["status"] == "pending"
    assert created_data["repository_id"] > 0
    fetch.assert_called_once_with("octocat", "Hello-World")

    detail = client.get(f"/api/v1/analyses/{created_data['id']}")

    assert detail.status_code == 200
    detail_data = detail.json()
    assert detail_data["status"] == "completed"
    assert detail_data["score"] == detail_data["result_json"]["total_score"]
    assert "ai_summary" in detail_data["result_json"]
    assert detail_data["full_name"] == "octocat/Hello-World"

    listed = client.get("/api/v1/analyses")
    assert listed.status_code == 200
    assert listed.json()[0]["id"] == created_data["id"]
    assert listed.json()[0]["grade"] == detail_data["result_json"]["grade"]


def test_create_analysis_rejects_invalid_url(client, monkeypatch):
    fetch = Mock()
    monkeypatch.setattr(analyses_api, "fetch_github_repo_data", fetch)

    response = client.post(
        "/api/v1/analyses",
        json={"url": "http://github.com/octocat/Hello-World"},
    )

    assert response.status_code == 400
    assert response.json()["detail"]
    fetch.assert_not_called()


def test_analysis_job_failure_is_persisted(client, monkeypatch):
    monkeypatch.setattr(
        analyses_api,
        "fetch_github_repo_data",
        Mock(side_effect=RuntimeError("GitHub fetch failed")),
    )

    created = client.post(
        "/api/v1/analyses",
        json={"url": "https://github.com/octocat/Hello-World"},
    )
    detail = client.get(f"/api/v1/analyses/{created.json()['id']}")

    assert created.status_code == 202
    assert created.json()["status"] == "pending"
    assert detail.json()["status"] == "failed"
    assert detail.json()["result_json"] == {"error": "GitHub fetch failed"}


def test_create_analysis_reuses_repository_row(client, monkeypatch, repository_data):
    monkeypatch.setattr(
        analyses_api,
        "fetch_github_repo_data",
        Mock(return_value=repository_data),
    )
    first = client.post(
        "/api/v1/analyses",
        json={"url": "https://github.com/octocat/Hello-World"},
    ).json()
    second = client.post(
        "/api/v1/analyses",
        json={"url": "https://github.com/octocat/Hello-World.git"},
    ).json()

    assert second["repository_id"] == first["repository_id"]
    db_generator = client.app.dependency_overrides[get_db]()
    db = next(db_generator)
    try:
        assert db.query(func.count(Repository.id)).scalar() == 1
        assert db.query(func.count(Analysis.id)).scalar() == 2
    finally:
        db_generator.close()


@pytest.mark.parametrize("method", ["get", "delete"])
def test_missing_analysis_returns_404(client, method):
    response = getattr(client, method)("/api/v1/analyses/999")

    assert response.status_code == 404


def test_delete_analysis_removes_record(client, monkeypatch, repository_data):
    monkeypatch.setattr(
        analyses_api,
        "fetch_github_repo_data",
        Mock(return_value=repository_data),
    )
    created = client.post(
        "/api/v1/analyses",
        json={"url": "https://github.com/octocat/Hello-World"},
    ).json()

    response = client.delete(f"/api/v1/analyses/{created['id']}")

    assert response.status_code == 204
    assert client.get(f"/api/v1/analyses/{created['id']}").status_code == 404

    db_generator = client.app.dependency_overrides[get_db]()
    db = next(db_generator)
    try:
        assert db.query(func.count(Analysis.id)).scalar() == 0
        assert db.query(func.count(Repository.id)).scalar() == 1
    finally:
        db_generator.close()
