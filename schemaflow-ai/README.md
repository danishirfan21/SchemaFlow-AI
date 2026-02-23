# SchemaFlow AI

Production-ready hybrid AI automation system for marketing operations. It converts unstructured inputs (docs, transcripts, forms) into validated, structured campaign strategy JSON and is designed to be orchestrated by n8n.

## Architecture

- **FastAPI** API for ingestion, LLM processing, validation, retries, and admin endpoints.
- **OpenAI** structured output via JSON Schema.
- **PostgreSQL/pgvector image** for durable logs and audit trail records.
- **n8n workflow** export (`n8n/workflow.json`) for webhook + mocked source triggers and multi-destination outputs.

## Project Structure

```text
app/
  main.py
  routes/
    process.py
  services/
    llm_service.py
    validation_service.py
  models/
    schema.py
  utils/
    retry.py
    logger.py
  db/
    database.py
    crud.py
  config.py
```

## API Endpoints

### `POST /process-input`

Input payload:

```json
{
  "source_type": "transcript",
  "raw_text": "Customer interview transcript ...",
  "metadata": {
    "client_name": "Acme Corp",
    "industry": "B2B SaaS"
  }
}
```

Returns validated structured output:

```json
{
  "request_id": "c4f7b7ff-4f67-4c6f-bc13-4f24556df6c8",
  "source_type": "transcript",
  "metadata": {
    "client_name": "Acme Corp",
    "industry": "B2B SaaS"
  },
  "strategy": {
    "ICP": {
      "industry": "B2B SaaS",
      "target_roles": ["VP Marketing", "Demand Generation Manager"],
      "pain_points": ["Pipeline inconsistency", "Low content conversion"],
      "budget_range": "$8k-$15k/month"
    },
    "Messaging": {
      "primary_hook": "Turn campaign chaos into repeatable pipeline",
      "value_proposition": "A structured ops system that increases speed and consistency",
      "objections": ["Tooling complexity", "Internal bandwidth"]
    },
    "Campaign_Plan": {
      "channels": ["LinkedIn", "Email", "Webinars"],
      "funnel_strategy": "TOFU thought leadership -> MOFU case study nurture -> BOFU demo sequence",
      "content_angles": ["Ops maturity", "Revenue predictability", "Execution playbooks"]
    },
    "Execution_Tasks": [
      {"task": "Create ICP-specific messaging matrix", "priority": "high"},
      {"task": "Launch 3-part nurture email sequence", "priority": "medium"}
    ]
  }
}
```

### `GET /admin/processed-inputs`

Returns recent requests for audit and observability.

### `GET /health`

Service health probe.

## Reliability Features

- Structured JSON logs with request IDs.
- Basic in-memory IP rate limiting.
- Request timeout control around LLM calls.
- Input size validation.
- Schema validation using Pydantic.
- Retry on invalid/failed LLM output (up to configured attempts).
- Persistent processing log in PostgreSQL.

## Setup

### 1) Environment

Create `.env` in project root:

```bash
OPENAI_API_KEY=your_api_key
OPENAI_MODEL=gpt-4.1-mini
LOG_LEVEL=INFO
REQUEST_TIMEOUT_SECONDS=45
MAX_INPUT_CHARS=20000
MAX_REQUESTS_PER_MINUTE=60
LLM_RETRY_ATTEMPTS=2
```

### 2) Run with Docker

```bash
docker compose up --build
```

API available at `http://localhost:8000`.

### 3) Run locally (optional)

```bash
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
uvicorn app.main:app --reload
```

## n8n Workflow

Import `n8n/workflow.json` in n8n.

Workflow includes:
1. Webhook trigger.
2. Mock branch conditions for Google Docs and Slack source tagging.
3. HTTP call to FastAPI `/process-input`.
4. Output fan-out to Notion mock API, Slack channel, and Google Sheets.
5. Webhook response back to caller.

## Test

```bash
pytest -q
```