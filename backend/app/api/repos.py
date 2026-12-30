from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.db.session import get_db
from app.models.repository import Repository
from app.schemas.repository import RepoResponse, RepoSubmitRequest
from app.services.github_client import (
    GitHubClientError,
    GitHubRateLimitExceeded,
    GitHubRepositoryNotFound,
    fetch_github_repo_metadata,
)
from app.services.github_guard import parse_github_repo_url

router = APIRouter(prefix="/api/v1/repos", tags=["repositories"])


@router.post("", response_model=RepoResponse)
def submit_repository(
    request: RepoSubmitRequest,
    db: Session = Depends(get_db),
) -> RepoResponse:
    try:
        owner, repo_name = parse_github_repo_url(request.url)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc

    try:
        metadata = fetch_github_repo_metadata(owner, repo_name)
    except GitHubRepositoryNotFound as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    except GitHubRateLimitExceeded as exc:
        raise HTTPException(status_code=502, detail=str(exc)) from exc
    except GitHubClientError as exc:
        raise HTTPException(status_code=502, detail=str(exc)) from exc

    repository = (
        db.query(Repository)
        .filter(Repository.full_name == metadata["full_name"])
        .first()
    )
    if repository is None:
        repository = Repository(
            full_name=metadata["full_name"],
            url=metadata["html_url"],
        )
        db.add(repository)
        db.commit()
        db.refresh(repository)

    return RepoResponse(
        id=repository.id,
        url=repository.url,
        **metadata,
    )
