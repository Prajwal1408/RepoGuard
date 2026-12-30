from datetime import datetime
from typing import Any

from pydantic import BaseModel


class AnalysisSubmitRequest(BaseModel):
    url: str


class AnalysisAcceptedResponse(BaseModel):
    id: int
    repository_id: int
    status: str
    created_at: datetime


class AnalysisListItem(BaseModel):
    id: int
    full_name: str
    url: str
    status: str
    score: int | None
    grade: str | None
    created_at: datetime


class AnalysisDetailResponse(AnalysisListItem):
    repository_id: int
    result_json: dict[str, Any] | None
