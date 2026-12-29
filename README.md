# GrowthX Backend

[![Live API](https://img.shields.io/badge/API-live-4CAF50?style=flat-square&logo=render&logoColor=white)](https://growthx-backend-2ihu.onrender.com/docs)
[![FastAPI](https://img.shields.io/badge/FastAPI-009688?style=flat-square&logo=fastapi&logoColor=white)](https://fastapi.tiangolo.com)
[![PostgreSQL](https://img.shields.io/badge/PostgreSQL-4169E1?style=flat-square&logo=postgresql&logoColor=white)](https://www.postgresql.org)
[![Frontend](https://img.shields.io/badge/frontend-Flutter-02569B?style=flat-square&logo=flutter&logoColor=white)](https://github.com/Harshagnih0tri/GrowthX)

FastAPI backend for GrowthX, a personal growth and habit-tracking app. Handles auth, habit/study/gym/water/weight tracking, dashboard aggregation, and an AI assistant with document-based Q&A (RAG).

**Live API:** https://growthx-backend-2ihu.onrender.com (interactive docs at `/docs`)
**Frontend repo:** https://github.com/Harshagnih0tri/GrowthX
**Try it:** [open the demo](https://harshagnih0tri.github.io/GrowthX/?demo=1), no sign-up needed. The first load can take a minute, because the free server sleeps when idle.

![The assistant answering from an uploaded plan](https://raw.githubusercontent.com/Harshagnih0tri/GrowthX/main/docs/assistant.jpg)

## Features

- JWT authentication (register/login)
- Habits CRUD, scoped per user
- Daily progress tracking (study minutes, gym status, water intake, weight)
- Goals CRUD
- Dashboard aggregation endpoint
- User profile
- AI assistant: Groq-powered chat, conversation history, document upload with embedding-based retrieval so the assistant can answer from a user's own uploaded documents
- Demo accounts: `POST /auth/demo` opens a private account with sample data that is deleted after a day
- Alembic-managed PostgreSQL schema

## How well does retrieval work?

I tested it with 20 questions about a sample document. The answer was in the top three chunks for 14 of them. After I changed the chunking to follow paragraphs and sentences, it was 20 of 20. The [evaluation](evals/README.md) has the method and its limits.

## Tech stack

FastAPI, SQLAlchemy 2.0, Alembic, PostgreSQL (`psycopg2`), `python-jose` + `passlib`/`bcrypt` for JWT auth, the Groq SDK for chat, Google GenAI for embeddings, `pypdf` for document parsing, served with Uvicorn.

## Architecture

```
app/
  main.py         # app assembly only — no business logic here
  config.py       # settings, loaded from environment variables
  database.py     # SQLAlchemy engine/session, get_db() dependency
  routers/        # HTTP layer — request in, response out
  models/         # SQLAlchemy ORM models
  schemas/        # Pydantic request/response contracts
  services/       # business logic
  repositories/   # database query layer
  core/           # JWT/security helpers, shared dependencies
```

Layered flow: a router validates the request and calls a service; the service holds business logic and calls a repository; the repository is the only layer that talks to the database.

## Local setup

1. Create and activate a virtual environment:
   ```bash
   python -m venv venv
   source venv/bin/activate      # Windows: venv\Scripts\activate
   ```
2. Install dependencies:
   ```bash
   pip install -r requirements.txt
   ```
3. Copy `.env.example` to `.env` and fill in your values (see **Environment variables** below).
4. Run migrations:
   ```bash
   alembic upgrade head
   ```
5. Start the server:
   ```bash
   uvicorn app.main:app --reload
   ```
6. Check it's alive: `http://127.0.0.1:8000/health`, and browse the API at `http://127.0.0.1:8000/docs`.

## Tests

The tests need a PostgreSQL database called `growthx_test`. They wipe it between tests and refuse to run on any other database.

```bash
pip install -r requirements-dev.txt
createdb growthx_test
pytest
```

They cover login and tokens, keeping one user's habits hidden from another, demo accounts, chunking, and choosing the three closest chunks for RAG. GitHub Actions runs them on every push.

## Environment variables

| Variable | Purpose |
|---|---|
| `DATABASE_URL` | PostgreSQL connection string |
| `SECRET_KEY` | JWT signing secret — set a strong, unique value in production |
| `ALGORITHM` | JWT algorithm (defaults to `HS256`) |
| `ACCESS_TOKEN_EXPIRE_MINUTES` | JWT lifetime |
| `GROQ_API_KEY` | Groq API key, powers the AI assistant |
| `GROQ_MODEL` | Groq model name |
| `GEMINI_API_KEY` | Google GenAI key, used for document embeddings |

None of these have safe production defaults baked into the code — `.env` (or your host's environment settings) is required.

## Deployment

Deployed on Render, auto-redeploying on push to `main`. CORS is intentionally open (`allow_origins=["*"]`) since auth is a Bearer token in the `Authorization` header rather than cookies, so there's no credentialed-request risk in allowing any origin.
