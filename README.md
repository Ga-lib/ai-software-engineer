# 🤖 Multi-Agent AI Software Engineer

A production-grade multi-agent system where six specialized AI agents collaborate — planning, researching, coding, reviewing, testing, and documenting — to turn a single natural-language request into a complete, tested, documented software artifact.

![Web UI after a finished run](docs/media/completed.png)

> 🌐 **Live demo:** https://ai-software-engineer-le4i.onrender.com (free hosting: the first visit can take about a minute while the server wakes up)
>
> **Or run it locally in one minute, no API key needed:** use the offline demo mode (see [Quick start](#-quick-start-offline-no-api-key)). The screenshots show a real run with GPT-OSS 120B on Groq.

---

## 🧠 What This Is

Instead of a single LLM call, this system models real software engineering as a **pipeline of collaborating agents**, orchestrated with **LangGraph**:

```
User Prompt
    │
    ▼
┌─────────────┐
│ Planner     │  Breaks the request into ordered subtasks
└──────┬──────┘
       ▼
┌─────────────┐
│ Research    │  Searches Stack Overflow, then notes context & pitfalls
└──────┬──────┘
       ▼
┌─────────────┐
│ Coding      │  Writes working Python code
└──────┬──────┘
       ▼
┌─────────────┐
│ Reviewer    │  Critically reviews the code for bugs & issues
└──────┬──────┘
       ▼
┌─────────────┐
│ Tester      │  Writes pytest tests, then runs them (opt-in)
└──────┬──────┘
       ▼
┌─────────────┐
│ Documentation│  Writes developer-facing docs for the result
└──────┬──────┘
       ▼
  Final Output
```

### Agent tools

- **Research → Stack Overflow search.** Before writing its notes, the Research agent looks up related questions with the free [Stack Exchange API](https://api.stackexchange.com/) (no key). The model gets them as context, and the questions found are listed under *Sources* in the notes, so every link is real. If the search fails, the agent carries on without it.
- **Tester → runs the tests.** With `RUN_GENERATED_TESTS=true`, the generated code and tests are saved as `solution.py` and `test_solution.py` in a temporary folder and run with pytest in a separate process. The pass/fail report is stored in `test_report` and shown in the UI.

> ⚠️ Running tests means running AI-written code on your server. It runs with a timeout, CPU, memory and file-size limits, and an environment without your secrets, but it is **not a full security sandbox** (it can still use the network and read files). It is off by default. Turn it on locally, or only where you trust who can submit requests.

Each agent reads from and writes to a **shared state object**, so every agent has full context of everything that ran before it — not just the immediately preceding step.

---

## 🏗️ Architecture Diagram

```mermaid
graph TD
    A[Client] -->|POST /tasks| B[FastAPI Route]
    B --> C[(PostgreSQL - Supabase)]
    B --> D[BackgroundTasks]
    D --> E[LangGraph Agent Pipeline]
    E --> F[Planner Agent]
    F --> G[Research Agent]
    G --> H[Coding Agent]
    H --> I[Reviewer Agent]
    I --> J[Tester Agent]
    J --> K[Documentation Agent]
    K --> L[Update Task Row]
    L --> C
    E -.->|status + output after every agent| C
    A -->|GET /tasks/id - polled by the web UI| B
    F & G & H & I & J & K -.->|Groq LLM API| M[[Groq / GPT-OSS 120B]]
```

---

## 🛠️ Tech Stack

| Layer | Technology |
|---|---|
| **API Framework** | FastAPI (async) |
| **Web UI** | Single HTML page with vanilla JS, served at `/` |
| **Agent Orchestration** | LangGraph |
| **LLM Provider** | Groq (GPT-OSS 120B by default, any Groq model via `GROQ_MODEL`), or an offline fake model for demos and tests |
| **Database** | PostgreSQL (Supabase-hosted) in production, SQLite locally and in tests |
| **ORM / Migrations** | SQLAlchemy (async) + Alembic |
| **Testing** | pytest, pytest-asyncio, httpx (unit tests + end-to-end tests on SQLite) |
| **Containerization** | Docker + Docker Compose |
| **CI/CD** | GitHub Actions |
| **Deployment** | Render |
| **Config** | Pydantic Settings + `.env` |

---

## 📁 Project Structure

```
ai-software-engineer/
│
├── app/
│   ├── agents/          # One file per AI agent (planner, research, coding, etc.)
│   ├── api/routes/       # FastAPI route handlers
│   ├── core/             # Config, logging, shared LLM client (llm.py)
│   ├── database/         # SQLAlchemy engine/session setup
│   ├── graph/            # LangGraph state, nodes, and workflow definition
│   ├── migrations/       # Alembic migration scripts
│   ├── models/           # SQLAlchemy ORM models
│   ├── prompts/          # System prompts, one per agent
│   ├── schemas/          # Pydantic request/response schemas
│   ├── services/         # Business logic layer (task_service.py)
│   ├── static/           # Web UI (index.html)
│   └── main.py           # FastAPI app entrypoint
│
├── docs/media/           # Screenshots
├── scripts/              # run_pipeline.py: run the agents from the command line
├── tests/                # Pytest suite (unit + end-to-end)
├── .github/workflows/    # CI pipeline
├── Dockerfile
├── docker-compose.yml
├── requirements.txt
└── .env.example
```

---

## ⚡ Quick start (offline, no API key)

```bash
git clone https://github.com/Ga-lib/ai-software-engineer.git
cd ai-software-engineer
python -m venv venv
source venv/bin/activate          # Windows: venv\Scripts\Activate.ps1
pip install -r requirements.txt

export LLM_PROVIDER=fake          # Windows: $env:LLM_PROVIDER="fake"
export RUN_GENERATED_TESTS=true   # optional: also run the generated tests
alembic upgrade head              # creates a local SQLite database (ai_engineer.db)
uvicorn app.main:app --reload
```

Open `http://127.0.0.1:8000`, type a request and watch the six agents run one by one.
The fake model returns clearly labelled placeholder output, so this shows the whole system working but does not write real code.
For real results, follow the setup below.

---

## 🚀 Getting Started Locally

### Prerequisites
- Python 3.12+
- A free [Groq API key](https://console.groq.com)
- Optional: a free [Supabase](https://supabase.com) project (PostgreSQL). Without one, the app uses a local SQLite file.

### Installation

```bash
git clone https://github.com/Ga-lib/ai-software-engineer.git
cd ai-software-engineer

python -m venv venv
venv\Scripts\Activate.ps1        # Windows
# source venv/bin/activate       # Mac/Linux

pip install -r requirements.txt
```

### Configuration

```bash
cp .env.example .env
```

Fill in `.env` with your Groq API key. Add your Supabase connection string to `DATABASE_URL`, or leave the SQLite default.

| Variable | Default | Meaning |
|---|---|---|
| `LLM_PROVIDER` | `groq` | `groq` for real calls, `fake` for the offline demo model |
| `GROQ_API_KEY` | – | Needed when `LLM_PROVIDER=groq` |
| `GROQ_MODEL` | `openai/gpt-oss-120b` | Any Groq chat model your account can use (see console.groq.com/docs/models) |
| `DATABASE_URL` | `sqlite+aiosqlite:///./ai_engineer.db` | Any SQLAlchemy async URL, e.g. `postgresql+asyncpg://...` |
| `FAKE_LLM_DELAY` | `0.8` | Seconds per agent in fake mode, so the UI shows progress |
| `RESEARCH_WEB_SEARCH` | `True` | Research agent searches Stack Overflow (skipped in fake mode) |
| `RUN_GENERATED_TESTS` | `False` | Tester agent runs the generated tests (see the warning above) |
| `TEST_RUN_TIMEOUT` | `30` | Seconds before a test run is stopped |
| `DEBUG` | `False` | Logs SQL and debug messages |

### Run database migrations

```bash
alembic upgrade head
```

### Run the app

```bash
uvicorn app.main:app --reload
```

Open `http://127.0.0.1:8000` for the web UI, or `http://127.0.0.1:8000/docs` for interactive API documentation.

### Run the agents from the command line

No server or database needed:

```bash
python scripts/run_pipeline.py "Write a Python function that checks if a number is prime" --out result.md
```

### Run tests

```bash
pytest -v
```

### Run with Docker

```bash
docker compose up
```

---

## 📡 API Reference

| Method | Endpoint | Description |
|---|---|---|
| `GET` | `/` | Web UI |
| `GET` | `/health` | Liveness check, shows the active LLM provider and model |
| `GET` | `/health/db` | Verifies database connectivity |
| `POST` | `/tasks` | Submits a request; agent pipeline runs in the background |
| `GET` | `/tasks/{id}` | Fetches a task's current status/result |
| `GET` | `/tasks` | Lists recent tasks |

**Example request:**

```bash
curl -X POST http://127.0.0.1:8000/tasks \
  -H "Content-Type: application/json" \
  -d '{"prompt": "Write a Python function that checks if a number is prime"}'
```

**Response fields include:** `status` (`pending` → `planning` → `researching` → `coding` → `reviewing` → `testing` → `documenting` → `completed`, or `failed`), `plan`, `research_notes`, `generated_code`, `review_notes`, `test_results` (the test code), `test_report` (the test run result), `documentation`, and a combined `result` field. Each agent's field is saved as soon as that agent finishes, so you can poll a running task to watch it. If an agent fails, the task becomes `failed` with an `error_message`, and the outputs of the agents that already finished are kept.

---

## 🧪 Testing Strategy

The test suite runs **fully offline**, in two layers:

- **Unit tests** mock the database session and the LangGraph graph, to check how the service reacts to each agent update, to failures midway, and to missing output.
- **Tool tests** run real pytest processes for the test runner (pass, fail, timeout, hidden secrets) and use a mocked HTTP transport for the Stack Overflow search.
- **End-to-end tests** run the real FastAPI app, the real LangGraph pipeline and a real SQLite database. Only the model is swapped for the offline fake provider.

This keeps the suite:

- Fast (runs in well under a second)
- Free (no Groq API usage per test run)
- Deterministic (no flaky network dependency)
- CI-friendly (runs the same way locally and on GitHub Actions)

Output quality from the real model is checked by hand, against a live Groq key.

---

## 🖼️ Screenshots

| A run in progress | Finished run (dark mode) |
|---|---|
| ![Agents running one by one](docs/media/running.png) | ![Finished run in dark mode](docs/media/completed-dark.png) |

<img src="docs/media/completed-mobile.png" alt="The web UI on a phone" width="300">

These screenshots show a real run of the request *"Write a Python function that checks if a number is prime"* with GPT-OSS 120B on Groq. The live site keeps `RUN_GENERATED_TESTS` off, so the test run shown (7 passed) is the same code and tests run locally with it turned on.

---

## 📄 License

MIT
