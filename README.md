# DataNexus AI

DataNexus AI turns raw e-commerce data into trusted business metrics and serves them through an API. The next stage is an AI assistant that answers business questions from that data, with SQL calculating every number.

The project uses the public [Brazilian E-Commerce dataset by Olist](https://www.kaggle.com/datasets/olistbr/brazilian-ecommerce) (about 99,000 orders).

## What we are building

![Target architecture of DataNexus AI: data foundation, AI runtime, agents, shared services and delivery](docs/images/target-architecture.png)

This is the **target** design, not only what exists today. Green parts are built or started, and blue parts are planned. The Status table below shows what works now.

## Status

| Area | Status |
|---|---|
| Bronze, Silver and Gold data pipeline on AWS | Working in dev |
| PostgreSQL database (Neon) with migrations and data load | Working in dev |
| REST API for orders, customers and analytics | Runs locally, not deployed yet |
| LLM service: settings, token budget, error handling | Built and tested, not connected to the API yet |
| Versioned prompt files with validation and a registry | Built and tested, not connected to the API yet |
| Prompt evaluation and tool permission rules | Built and tested, not connected to the API yet |
| Structured outputs | In progress |
| Tool calling: order, customer, delivery and seller tools with permission checks | Built and tested, not connected to the API yet |
| Analytics agent: LangGraph workflow with limits and error handling | Built and tested, not connected to the API yet |
| RAG, MCP, web interface, cloud deployment of the app | Planned |

## What runs today

```mermaid
flowchart LR
    CSV[9 Olist CSV files] --> B[(S3 Bronze)]

    subgraph SF[AWS Step Functions]
        BV[Bronze Lambda<br/>verify files] --> SP[Silver Lambda<br/>clean and validate] --> GP[Gold Lambda<br/>facts and KPIs]
    end

    B --> BV
    SP --> S[(S3 Silver)]
    GP --> G[(S3 Gold)]
    SF -. on failure .-> SNS[SNS email alert]

    G --> L[Data load workflow] --> PG[(PostgreSQL on Neon)]
    PG --> API[FastAPI]
    LG[Local Gold files] --> D[DuckDB queries] --> API
```

| Layer | What happens |
|---|---|
| **Bronze** | Keeps the original CSV files unchanged. A Lambda compares each file's SHA-256 checksum with a manifest. |
| **Silver** | Checks the data against the YAML contracts, cleans it and writes Parquet files. |
| **Gold** | Uses DuckDB SQL to build three fact tables, one location dimension and two KPI tables. |

Each Silver and Gold run gets its own run ID, for example `20261226T175943Z-0d5f4d4d`. The orders in PostgreSQL store the Gold run ID they came from, so every row can be traced back.

## Project structure

```text
app/
  api/                 HTTP endpoints
  schemas/             Request and response models
  services/analytics/  Runs the approved DuckDB queries
  db_pg/               PostgreSQL models, session and lookups
  ai/
    config.py          LLM settings
    llm/               OpenAI service and token budget checker
    prompts/           Versioned prompts; registry.yaml sets the active one
    agents/            Response formats for the agents
    guardrails/        Which tools a user is allowed to use
    evaluations/       Compares prompt versions on test questions
    demos/             Small learning scripts
    scripts/           Checks for your LLM setup
    tests/             Tests for the AI code
contracts/olist/       Expected columns and rules for each source file
data_ingestion/        Loads Gold data into PostgreSQL
infrastructure/        Terraform modules and the dev environment
lambdas/               Bronze, Silver and Gold Lambda functions
migrations/            Alembic database migrations
scripts/               Upload, clean, build and query the data
sql/gold/              Builds the Gold tables
sql/analytics/         The approved business queries
tests/                 Pipeline and API tests
```

## Getting started

You need [conda](https://docs.conda.io/) and Git. The commands below are for Bash; on Windows, use Git Bash. Run them from the project folder.

### 1. Install

```bash
conda env create -f environment.yml
conda activate datanexus
python -m pip install -r requirements.txt -r requirements-dev.txt
cp .env.example .env
```

### 2. Add your settings

Edit `.env`. It is ignored by Git, so never put real values in `.env.example`.

| Setting | Needed for |
|---|---|
| `NEON_POSTGRES_URI` | Order and customer endpoints (pooled address) |
| `NEON_POSTGRES_DIRECT_URI` | Database migrations (direct address) |
| `OPENAI_API_KEY` | OpenAI requests |
| `OPENAI_MODEL` | OpenAI requests; the example file uses `gpt-6-luna` |

These are optional: `OPENAI_REASONING_EFFORT`, `OPENAI_MAX_OUTPUT_TOKENS`, `OPENAI_TIMEOUT_SECONDS` and `OPENAI_MAX_RETRIES`. The defaults are in `app/ai/config.py`.

### 3. Run the tests

```bash
python -m pytest -q
```

The tests need no AWS, database or OpenAI access. Tests that use real data are skipped unless you turn them on:

| Variable | Tests |
|---|---|
| `RUN_POSTGRES_INTEGRATION=1` | Real PostgreSQL lookups |
| `RUN_ANALYTICS_INTEGRATION=1` | Real local Gold files |

### 4. Build the data locally

Download the nine CSV files from Kaggle into `data/raw/olist_ecommerce/`, then run:

```bash
python scripts/clean_olist.py
python scripts/gold_olist.py --run-id <silver-run-id>
python scripts/query_gold.py --run-id <gold-run-id>
```

The first command prints the folder it created, and the last part of that path is the Silver run ID. The second command prints the Gold run ID. The results are saved in `data/processed/`, which is ignored by Git.

### 5. Start the API

```bash
python -m uvicorn app.main:app --reload
```

Open <http://127.0.0.1:8000/docs> to try the endpoints.

## API

| Endpoint | Returns | Reads from |
|---|---|---|
| `GET /health`, `GET /ready` | Application status | – |
| `GET /api/v1/orders/{order_id}` | Order details, items, delivery dates and `is_late` | PostgreSQL |
| `GET /api/v1/customers/{customer_unique_id}/orders` | A customer's orders, in pages | PostgreSQL |
| `GET /api/v1/analytics/queries` | The approved query names | – |
| `GET /api/v1/analytics/{query_name}?run_id=...` | Results of one approved query | Local Gold files |

The approved queries are `seller_performance`, `delivery_performance`, `monthly_sales`, `product_performance` and `customer_satisfaction`. The API never runs SQL sent by a user, and returns at most 100 rows.

An order is **late** when its delivery date is after the estimated date. The time of day is ignored. `is_late` is `null` when either date is missing.

## LLM service

`OpenAIService` is the only place the application should call OpenAI:

```python
from app.ai.llm.openai_service import OpenAIService

service = OpenAIService()
try:
    result = service.generate(
        instructions="You are an e-commerce assistant.",
        user_input="What does late delivery rate mean?",
    )
    print(result.text, result.total_tokens)
finally:
    service.close()
```

Provider errors are raised as `LLMServiceError` with a short message. The tests use a fake client, so they are free.

Run scripts under `app/` as modules, with dots and no `.py`:

```bash
python -m app.ai.scripts.check_llm_config          # free, checks your settings
python -m app.ai.demos.token_budget_demo           # free
python -m app.ai.demos.openai_service_demo         # sends a small paid request
```

## Deployment

GitHub Actions deploys to the dev environment in `ca-central-1`. AWS access uses short-lived OIDC credentials, so no AWS keys are stored in GitHub.

> **Careful:** a push to `develop` can change real infrastructure. Terraform changes are applied to AWS and database migrations are applied to Neon, both without a manual approval step.

| Workflow | Starts when | What it does |
|---|---|---|
| Tests | Code, SQL, tests or requirements change; every pull request | Runs the test suite |
| Terraform Deploy (dev) | `infrastructure/terraform/` changes | Checks, plans and applies |
| Bronze Verify Lambda Build | Bronze Lambda changes | Tests it and publishes a ZIP to S3 |
| Silver Lambda Image Publish | Silver code or contracts change | Tests, scans and publishes a Docker image to ECR |
| Gold Lambda Image Build and Publish | Gold code or SQL changes | Tests, scans and publishes a Docker image to ECR |
| PostgreSQL Schema Migration | Models or migrations change | Applies the migrations |
| PostgreSQL Data Load | Started by hand with a Gold run ID | Validates the data, then loads it if `apply` is selected |

**Publishing a Lambda does not deploy it.** After the build finishes, put the new ZIP path or image digest in `infrastructure/terraform/environments/dev/release.auto.tfvars` and push. Terraform then updates the Lambda.

## Database changes

1. Edit `app/db_pg/models.py`.
2. Create a migration: `python -m alembic revision --autogenerate -m "describe the change"`
3. Read the new file in `migrations/versions/` before you commit it.
4. Push to `develop`. The workflow applies it.

## Working on the project

- Work goes to the `develop` branch.
- Start commit messages with the area you changed: `INFRA -`, `BRONZE -`, `SILVER -`, `GOLD -`, `DB -`, `API -` or `AI -`.
- Run the tests before you push.
- Never commit `.env`, keys, connection strings or AWS account IDs.
