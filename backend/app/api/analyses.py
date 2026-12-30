import logging

from fastapi import APIRouter, BackgroundTasks, Depends, HTTPException, Response, status
from sqlalchemy import func
from sqlalchemy.orm import Session, joinedload

from app.db.session import SessionLocal, get_db
from app.models.repository import Analysis, Repository
from app.schemas.analysis import (
    AnalysisAcceptedResponse,
    AnalysisDetailResponse,
    AnalysisListItem,
    AnalysisSubmitRequest,
)
from app.services.auditor import audit_repository
from app.services.github_fetcher import fetch_github_repo_data
from app.services.github_guard import parse_github_repo_url
from app.services.llm_reviewer import review_audit

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/api/v1/analyses", tags=["analyses"])


def _process_analysis(analysis_id: int, owner: str, repo_name: str) -> None:
    try:
        with SessionLocal() as db:
            analysis = db.get(Analysis, analysis_id)
            if analysis is None:
                return
            analysis.status = "running"
            db.commit()

        repository_data = fetch_github_repo_data(owner, repo_name)
        audit_result = audit_repository(repository_data)
        ai_summary = review_audit(audit_result)
        result_json = {**audit_result, "ai_summary": ai_summary}

        with SessionLocal() as db:
            analysis = db.get(Analysis, analysis_id)
            if analysis is None:
                return
            analysis.score = audit_result["total_score"]
            analysis.result_json = result_json
            analysis.status = "completed"
            db.commit()
    except Exception as exc:
        logger.exception("Analysis %s failed", analysis_id)
        with SessionLocal() as db:
            analysis = db.get(Analysis, analysis_id)
            if analysis is None:
                return
            analysis.result_json = {"error": str(exc) or exc.__class__.__name__}
            analysis.status = "failed"
            db.commit()


def _grade(analysis: Analysis) -> str | None:
    if isinstance(analysis.result_json, dict):
        grade = analysis.result_json.get("grade")
        return grade if isinstance(grade, str) else None
    return None


@router.post(
    "",
    response_model=AnalysisAcceptedResponse,
    status_code=status.HTTP_202_ACCEPTED,
)
def create_analysis(
    request: AnalysisSubmitRequest,
    background_tasks: BackgroundTasks,
    db: Session = Depends(get_db),
) -> AnalysisAcceptedResponse:
    try:
        owner, repo_name = parse_github_repo_url(request.url)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc

    full_name = f"{owner}/{repo_name}"
    repository = (
        db.query(Repository)
        .filter(func.lower(Repository.full_name) == full_name.lower())
        .first()
    )
    if repository is None:
        repository = Repository(
            full_name=full_name,
            url=f"https://github.com/{owner}/{repo_name}",
        )
        db.add(repository)
        db.flush()

    analysis = Analysis(repository_id=repository.id, status="pending")
    db.add(analysis)
    db.commit()
    db.refresh(analysis)
    background_tasks.add_task(_process_analysis, analysis.id, owner, repo_name)

    return AnalysisAcceptedResponse(
        id=analysis.id,
        repository_id=analysis.repository_id,
        status=analysis.status,
        created_at=analysis.created_at,
    )


@router.get("", response_model=list[AnalysisListItem])
def list_analyses(db: Session = Depends(get_db)) -> list[AnalysisListItem]:
    analyses = (
        db.query(Analysis)
        .options(joinedload(Analysis.repository))
        .order_by(Analysis.created_at.desc(), Analysis.id.desc())
        .limit(30)
        .all()
    )
    return [
        AnalysisListItem(
            id=analysis.id,
            full_name=analysis.repository.full_name,
            url=analysis.repository.url,
            status=analysis.status,
            score=analysis.score,
            grade=_grade(analysis),
            created_at=analysis.created_at,
        )
        for analysis in analyses
    ]


@router.get("/{analysis_id}", response_model=AnalysisDetailResponse)
def get_analysis(
    analysis_id: int,
    db: Session = Depends(get_db),
) -> AnalysisDetailResponse:
    analysis = (
        db.query(Analysis)
        .options(joinedload(Analysis.repository))
        .filter(Analysis.id == analysis_id)
        .first()
    )
    if analysis is None:
        raise HTTPException(status_code=404, detail="Analysis not found")
    return AnalysisDetailResponse(
        id=analysis.id,
        repository_id=analysis.repository_id,
        full_name=analysis.repository.full_name,
        url=analysis.repository.url,
        status=analysis.status,
        score=analysis.score,
        grade=_grade(analysis),
        created_at=analysis.created_at,
        result_json=analysis.result_json,
    )


@router.delete("/{analysis_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_analysis(
    analysis_id: int,
    db: Session = Depends(get_db),
) -> Response:
    analysis = db.query(Analysis).filter(Analysis.id == analysis_id).first()
    if analysis is None:
        raise HTTPException(status_code=404, detail="Analysis not found")
    db.delete(analysis)
    db.commit()
    return Response(status_code=status.HTTP_204_NO_CONTENT)
