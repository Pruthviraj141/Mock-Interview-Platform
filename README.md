# AI Placement Arena

An AI-assisted mock interview platform for students preparing for placement interviews. Built with Next.js and FastAPI, the project explores resume-based preparation, voice interview sessions, and structured feedback.

## Features

- Resume upload and structured profile extraction from PDF or DOCX.
- Company- and role-specific interview sessions.
- Voice interview session tracking and evaluation of strengths, gaps and scores.
- Bring-your-own API key preferences for AI providers.

The repository is a development-stage project; external AI services and credentials must be configured for the full workflow.

## Prerequisites
- Node.js (v20+)
- Python (3.11+)
- pnpm

## Bootstrapping Locally

Review `.env.example` and configure the services needed for your local setup. The API defaults to SQLite for development; the repository also includes a PostgreSQL Docker Compose configuration. Keep service credentials out of Git.

### 1. Web (Next.js)
```bash
cd apps/web
pnpm install
pnpm dev
```

### 2. API (FastAPI)
```bash
cd apps/api
python -m venv venv
source venv/bin/activate
pip install -r requirements.txt
uvicorn main:app --reload
```
