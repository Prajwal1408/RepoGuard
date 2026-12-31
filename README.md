# RepoGuard

RepoGuard is a web app that analyzes public GitHub repositories and scores their documentation, setup, and onboarding quality out of 100. Paste a GitHub repo link to get a clear score, category breakdown, actionable fixes, and an optional AI-generated summary.

## What It Does

- Checks `README.md`, setup files (`requirements.txt`, `package.json`, `pyproject.toml`, `.env.example`, `Dockerfile`, etc.), license, tests, and CI workflows
- Validates GitHub URLs and blocks unsafe/invalid links (SSRF protection)
- Runs audits in the background and updates results automatically
- Saves past audits so you can search, revisit, re-audit, or delete them
- Exports reports as JSON or Markdown

## Tech Stack

- **Backend:** Python, FastAPI, SQLAlchemy, Alembic, SQLite, Pytest
- **Frontend:** React, Vite, Tailwind CSS
- **Deployment:** Docker & Docker Compose

## Getting Started

### Backend

```bash
cd backend
python -m venv .venv
.\.venv\Scripts\Activate.ps1   # On macOS/Linux: source .venv/bin/activate
pip install -r requirements.txt
copy .env.example .env         # Optional: add GITHUB_TOKEN or LLM_API_KEY
alembic upgrade head
uvicorn app.main:app --reload
