from pydantic import BaseModel


class RepoSubmitRequest(BaseModel):
    url: str


class RepoResponse(BaseModel):
    id: int
    url: str
    full_name: str
    description: str | None
    default_branch: str
    stargazers_count: int
    language: str | None
    html_url: str
