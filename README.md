# Incident Triage Copilot (LangGraph + Ollama) — API + MCP

A resume-ready project that uses **LangGraph** to orchestrate an incident triage workflow locally using an **Ollama** LLM.
It exposes the same triage engine through:

- **FastAPI** (`POST /triage`) for normal service/API usage
- **MCP Server** (stdio) to let future agent hosts/IDEs call `triage_incident` as a tool

## What it does

Given an incident blob (stack trace / log snippet / metric notes), it returns structured JSON:

- `category` (kafka/database/auth/network/memory/config/unknown)
- `hypotheses` (ranked causes with confidence + evidence snippets copied from the input)
- `runbook` (actionable steps)
- `suggested_fix`
- `questions_for_user`
- `slack_summary`

## Architecture

Single source of truth:

- `core/triage_engine.py` (LangGraph graph + routing to specialized subgraphs)

Two adapters:

- `api/main.py` (FastAPI)
- `mcp/server.py` (MCP stdio tool)

## Prerequisites

1) Install Ollama and start it:
```bash
ollama serve
```

2) Pull a model (fast + small):
```bash
ollama pull llama3.2:3b
```

> You can switch models later by updating `MODEL` in `.env`.

## Setup

```bash
python -m venv .venv
source .venv/bin/activate   # mac/linux
pip install -r requirements.txt

cp .env.example .env
# optional: edit MODEL in .env
```

## Run the API locally

```bash
uvicorn api.main:app --reload --port 8080
```

Open Swagger UI:
- http://localhost:8080/docs

Health:
- http://localhost:8080/health

## Test locally with fixtures (no real data needed)

In another terminal (while the API is running):

```bash
python eval/run_eval.py
```

Fixtures are stored in:
- `eval/fixtures/*.json`

### Add your own fixtures
Create a new JSON file in `eval/fixtures/`:
```json
{
  "id": "incident_999",
  "text": "paste logs here...",
  "expected_category": "network",
  "expected_keywords": ["timeout", "dns"]
}
```

## Run the MCP server (stdio)

This exposes a tool named `triage_incident(text: str) -> dict`.

```bash
python -m mcp.server
```

> Note: stdio MCP servers must not print to stdout. This project logs to stderr only.

## Extending to more agents

To add new specialized triage flows:
1. Add a new category to `core/prompts.py` and update `ALLOWED`
2. Create a new generator node in `core/triage_engine.py`
3. Update `route_from_category()` to send the category to the new node
4. Add fixtures to validate behavior

## Switching to ChatGPT later

When you're ready, swap the LLM in `core/triage_engine.py` from `ChatOllama` to a hosted model.
All routing, tools, eval, API, and MCP adapters remain the same.

---

### Disclaimer
This is a learning/demo project. Always follow your organization’s security policies and redact sensitive data before using logs.
