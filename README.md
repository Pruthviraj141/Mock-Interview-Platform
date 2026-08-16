# AI Placement Arena

AI Interview Infrastructure Platform for Indian Students.

## Prerequisites
- Node.js (v20+)
- Python (3.11+)
- pnpm

## Bootstrapping Locally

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
