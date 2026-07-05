# AI Operations Intelligence Platform

An end-to-end operations intelligence platform combining FastAPI, PostgreSQL,
SQLAlchemy, production ETL, Streamlit, Plotly, Isolation Forest anomaly detection,
LangChain text-to-SQL, SOP retrieval with FAISS, and GPT-generated executive
intelligence.

## Capabilities

- Olist and Amazon Reviews CSV processing with delivery feature engineering.
- Paginated operational analytics and KPI APIs.
- Interactive Streamlit views for orders, revenue, reviews, products, and sellers.
- Guarded natural-language-to-SQL with auditable results and explanations.
- PDF SOP ingestion, OpenAI embeddings, FAISS retrieval, and grounded answers.
- Isolation Forest detection for delivery, revenue, rating, seller, and return risk.
- Weekly and monthly executive reports, root-cause analysis, recommendations, and
  risk assessments grounded in platform evidence.

## Project structure

```text
backend/
├── alembic.ini
├── alembic/
│   ├── env.py
│   └── versions/
├── .env.example
├── requirements.txt
└── app/
    ├── main.py
    ├── api/
    ├── config/
    ├── database/
    ├── etl/
    ├── models/
    ├── repositories/
    ├── services/
    └── utils/
dashboard/
├── Home.py
├── core/
└── pages/
docker-compose.yml
```

## Docker quick start

Prerequisites are Docker with Compose support and an OpenAI API key for AI
features. Analytics and health endpoints can run without an OpenAI key.

```bash
cp .env.example .env
# Edit .env: set a strong POSTGRES_PASSWORD and OPENAI_API_KEY.
docker compose up --build -d
docker compose ps
```

- FastAPI: `http://localhost:8000`
- OpenAPI documentation: `http://localhost:8000/docs`
- Streamlit: `http://localhost:8501`

The `postgres_data` volume persists PostgreSQL and `backend_data` persists raw and
processed datasets plus the FAISS index. To run ETL in Docker, copy source files
into the backend volume and invoke the pipeline:

```bash
docker compose cp olist_orders_dataset.csv backend:/app/data/raw/olist_orders_dataset.csv
docker compose cp amazon_reviews.csv backend:/app/data/raw/amazon_reviews.csv
docker compose exec backend python -m app.etl.pipeline
```

Stop services without deleting persistent data:

```bash
docker compose down
```

Use `docker compose down -v` only when intentionally deleting PostgreSQL and all
indexed/processed data.

## Local setup

Run these commands from the repository root:

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r backend/requirements.txt
cp backend/.env.example backend/.env
cd backend
uvicorn app.main:app --reload
```

The API is available at `http://127.0.0.1:8000`. Use `GET /` for the welcome
response, `GET /health` for the process health check, and `GET /health/database`
to verify PostgreSQL connectivity. Interactive API documentation is at `/docs`.

## Configuration

The application reads settings from process environment variables. During local
development, `python-dotenv` also loads values from `.env` in the current working
directory. The example file documents the supported settings, including the
SQLAlchemy PostgreSQL connection URL.

## Database migrations

Run Alembic commands from `backend/` so the application package is importable:

```bash
cd backend
alembic revision --autogenerate -m "describe schema change"
alembic upgrade head
```

All future ORM models must inherit from `app.database.base.Base`. Their modules
must also be imported in `alembic/env.py` before using autogenerate.

## ETL pipeline

Phase 3 processes Olist orders and Amazon reviews. Place the source CSVs at the
paths configured by `OLIST_CSV_PATH` and `AMAZON_CSV_PATH`, ensure PostgreSQL is
available, and run from `backend/`:

```bash
cd backend
python -m app.etl.pipeline
```

Successful runs write `olist_orders_processed.csv` and
`amazon_reviews_processed.csv` under `PROCESSED_DATA_DIR`, then transactionally
replace the PostgreSQL tables `olist_orders_processed` and
`amazon_reviews_processed`. Empty transformed datasets are never loaded.

### Transformations

Both datasets undergo these common transformations:

1. CSV extraction preserves the source columns and disables mixed-type chunk
   inference.
2. Leading and trailing whitespace is removed from text fields. Empty strings
   and the textual markers `null`, `None`, and `N/A` become proper missing values.
3. Completely empty records are removed.
4. Duplicate records are removed deterministically, retaining the first record.

Olist orders then undergo these dataset-specific transformations:

1. The order identifier and three timestamps needed for delivery metrics are
   required. Missing columns fail the pipeline with a clear validation error.
2. Rows without an order ID are dropped because they cannot be traced or loaded
   reliably. Duplicate order IDs are reduced to their first occurrence.
3. Available order timestamp columns are parsed as UTC. Invalid values become
   missing timestamps rather than aborting or using an incorrect date.
4. `delivery_days` is actual customer delivery time minus purchase time, expressed
   in fractional days and rounded to two decimals. Impossible negative durations
   become missing.
5. `delay_days` is actual delivery time minus estimated delivery time in fractional
   days. Positive values are late; zero is on time; negative values are early.
6. `is_late` is true when `delay_days > 0`, false otherwise, and missing when a
   delivery or estimate timestamp is unavailable.

Amazon reviews then undergo these dataset-specific transformations:

1. Known rating columns are converted to numeric values. Values outside the
   one-to-five range become missing; ratings are not fabricated or imputed.
2. Missing review text and summaries become empty text so valid rating-only
   reviews remain usable.
3. `unixReviewTime` is interpreted as Unix seconds. Other columns whose names
   indicate dates or timestamps are parsed as UTC. Invalid timestamps become
   missing.
4. Known review, reviewer, and product identifiers form the deduplication key
   when present. Otherwise, exact duplicate rows are removed.

Delivery features are only created for Olist orders. Amazon review exports do not
contain purchase, estimated-delivery, and actual-delivery timestamps, so deriving
those features for reviews would manufacture unsupported data.

## Analytics API

Phase 5 exposes read-only analytics through a router → service → repository
architecture. Collection endpoints accept `limit` (1–500, default 100) and
`offset` (default 0).

| Endpoint | Result |
| --- | --- |
| `GET /orders` | Paginated processed Olist orders |
| `GET /dashboard` | KPIs plus five recent orders and reviews |
| `GET /kpis` | Order, delivery, lateness, review, and rating metrics |
| `GET /reviews` | Paginated processed Amazon reviews |
| `GET /products` | Products ranked by review count with average rating |
| `GET /sellers` | Sellers ranked by associated record count |

The analytics repository detects common Amazon product and rating column names
because public exports use different schemas. If the loaded Olist data does not
contain `seller_id`, `/sellers` returns an empty page. Missing processed tables or
database outages return HTTP 503; database implementation details are not exposed.

### Layer responsibilities

- `api/analytics.py` owns HTTP routing, query validation, dependency injection,
  and response schemas. Controllers do not contain SQL or analytics rules.
- `services/analytics.py` defines application operations and combines repository
  results into pagination, KPI, and dashboard responses.
- `repositories/analytics.py` owns SQLAlchemy access, schema inspection, safe
  identifier quoting, pagination queries, and database aggregations.
- `models/analytics.py` defines stable Pydantic response contracts independently
  of the varying processed CSV schemas.

## Streamlit dashboard

Phase 6 provides a multipage dashboard under `dashboard/` with Home, Orders,
KPIs, Revenue, Reviews, Products, and Sellers pages. Install and start it from the
repository root after FastAPI is running:

```bash
python -m pip install -r dashboard/requirements.txt
cp dashboard/.env.example dashboard/.env
streamlit run dashboard/Home.py
```

`FASTAPI_BASE_URL` controls the backend address and `API_TIMEOUT_SECONDS` controls
request timeouts. The shared HTTP client pools connections and retries transient
502, 503, and 504 responses for idempotent GET requests.

### Dashboard architecture

```text
Streamlit page
    ↓
Shared UI and DataFrame helpers
    ↓
AnalyticsAPIClient
    ↓ HTTP/JSON
FastAPI analytics router
    ↓
Service → repository → PostgreSQL
```

- `dashboard/Home.py` is the Streamlit entry point and platform summary.
- `dashboard/pages/` contains one presentation module for each analysis area.
- `dashboard/core/api_client.py` owns HTTP transport, retry behavior, timeouts,
  response validation, and controlled client errors.
- `dashboard/core/ui.py` owns cached client construction, backend error display,
  KPI cards, record normalization, and schema-column selection.
- `dashboard/core/config.py` loads dashboard environment configuration.

Pages never connect directly to PostgreSQL. FastAPI remains the system boundary
for analytics, authorization, validation, and future API evolution. Plotly renders
interactive charts, while Streamlit owns page layout and tabular exploration.

Revenue is calculated only when order responses include a recognized monetary
column. The current orders-only Olist ETL source may not include one; in that case
the Revenue page explains which upstream data is required rather than presenting
fabricated values. Seller charts follow the same rule for `seller_id`.

## AI analytics assistant

Phase 7 adds `POST /assistant` and an AI Assistant Streamlit page. Configure
`OPENAI_API_KEY` through `backend/.env` or a deployment secret manager. The model,
row cap, and SQL timeout are controlled by `OPENAI_MODEL`, `AI_MAX_RESULT_ROWS`,
and `AI_SQL_TIMEOUT_MS`.

Example request:

```bash
curl -X POST http://127.0.0.1:8000/assistant \
  -H 'Content-Type: application/json' \
  -d '{"question":"Why did delivery delays increase?"}'
```

Every successful response contains the validated SQL, bounded result records, and
an evidence-grounded business explanation:

```json
{
  "sql": "SELECT ...",
  "results": [],
  "business_explanation": "..."
}
```

### Assistant architecture

```text
Question
  → FastAPI controller
  → Assistant service
  → LangChain + GPT structured SQL plan
  → SQLGlot safety validation
  → read-only repository execution
  → LangChain + GPT business explanation
  → SQL + results + explanation
```

- `api/assistant.py` validates HTTP input and injects the assistant service.
- `services/assistant.py` owns the two-stage LangChain workflow and prompts. The
  first GPT call generates a structured SQL plan; the second interprets only the
  executed query and returned evidence.
- `repositories/assistant.py` exposes only processed analytics schemas, validates
  PostgreSQL syntax, allowlists tables, rejects mutation/administrative statements,
  executes a read-only transaction, applies a statement timeout, and caps rows.
- `models/assistant.py` defines the external API and internal structured GPT
  contracts.

The model is never trusted as the SQL security boundary. Production deployments
should additionally use a dedicated PostgreSQL role with `SELECT` privileges only
on the two processed analytics tables. Questions requiring absent fields—such as
seller delay analysis before seller data is loaded—return HTTP 422 instead of a
fabricated answer.

## SOP retrieval-augmented generation

Phase 8 adds PDF ingestion, persistent FAISS retrieval, and SOP-grounded question
answering. It is available through the SOP Assistant Streamlit page or these APIs:

```bash
curl -X POST http://127.0.0.1:8000/rag/documents \
  -F 'files=@warehouse-sop.pdf'

curl -X POST http://127.0.0.1:8000/rag/ask \
  -H 'Content-Type: application/json' \
  -d '{"question":"What is the escalation process for a delayed shipment?"}'
```

### Embedding pipeline

1. `POST /rag/documents` accepts bounded PDF uploads and verifies both the media
   type and PDF file signature.
2. PyPDF extracts non-empty text page by page. Password-protected and image-only
   PDFs are rejected because they do not provide extractable text.
3. SHA-256 content hashes prevent duplicate documents from being indexed, including
   during concurrent requests.
4. LangChain's `RecursiveCharacterTextSplitter` creates 1,000-character chunks
   with 200 characters of overlap by default. Source filename, page number, start
   position, document hash, and chunk ID remain attached as metadata.
5. `OpenAIEmbeddings` converts chunks into vectors using
   `text-embedding-3-small` by default.
6. FAISS stores vectors and metadata under `FAISS_INDEX_PATH`. A manifest records
   document hashes and the embedding model, preventing incompatible model changes.

### Retriever

The question is embedded with the same model used during ingestion. FAISS performs
similarity search and returns the nearest `RAG_TOP_K` chunks with distance scores.
A file lock coordinates reads and writes across application worker processes. If
no index exists, the API returns HTTP 409 instead of sending an empty prompt.

### Context injection

Retrieved chunks are labeled with source and page metadata and inserted into a
dedicated GPT system prompt. The prompt treats document text as untrusted reference
data, rejects embedded instructions, requires source labels, prohibits outside
knowledge, and requires an explicit insufficient-evidence answer when necessary.
The API returns both the answer and the exact retrieved source excerpts so clients
can audit the evidence.

Configuration:

```env
OPENAI_EMBEDDING_MODEL=text-embedding-3-small
FAISS_INDEX_PATH=data/faiss/sop_index
RAG_CHUNK_SIZE=1000
RAG_CHUNK_OVERLAP=200
RAG_TOP_K=5
MAX_PDF_BYTES=10485760
```

The configured FAISS directory must be application-owned because LangChain's local
FAISS metadata loading uses Python deserialization. Do not populate it from an
untrusted archive or shared upload directory.

## Anomaly detection

Phase 9 exposes `GET /anomalies` and an Anomaly Detection Streamlit page. Pass an
optional category to run one detector:

```bash
curl 'http://127.0.0.1:8000/anomalies?category=delivery_spikes'
```

Supported categories are `delivery_spikes`, `revenue_anomalies`, `rating_drops`,
`seller_issues`, and `return_spikes`. Each category reports whether its required
source data is available, the number of observations modeled, detected anomalies,
the Isolation Forest score, and supporting metrics.

### ML pipeline

```text
Processed PostgreSQL tables
  → bounded column extraction
  → type and timestamp normalization
  → daily or seller-level feature engineering
  → standardization
  → Isolation Forest
  → directional business rules
  → API response and Plotly dashboard
```

1. The repository discovers available columns and reads only fields needed by the
   detectors, capped by `ANOMALY_MAX_ROWS`. Missing dimensions remain independent;
   for example, absent review data does not prevent delivery detection.
2. Delivery, revenue, ratings, and returns are aggregated daily. Sellers are
   aggregated by average delay, late-order rate, and order volume.
3. Invalid timestamps and nonnumeric measurements become missing and are excluded
   at the analytical grain. At least `ANOMALY_MIN_SAMPLES` valid periods or sellers
   are required before fitting.
4. Features are standardized, then Isolation Forest uses 200 trees, a fixed random
   seed, and configurable contamination. The returned anomaly score is the negated
   decision function, so larger values indicate stronger outliers.
5. Business-direction filters retain high delivery durations, low ratings, high
   return rates, and high seller risk. Revenue retains both positive and negative
   outliers because either direction can be operationally material.

No missing metric is inferred. Revenue requires a monetary order field, seller
issues require `seller_id`, and return spikes require explicit return or refund
statuses. Categories lacking those inputs return an explanation and no anomalies.

Configuration:

```env
ANOMALY_CONTAMINATION=0.05
ANOMALY_MIN_SAMPLES=10
ANOMALY_MAX_ROWS=250000
ANOMALY_MAX_RESULTS=100
```

## Executive intelligence

Phase 10 combines period-bounded KPIs, low-rating customer reviews, Isolation
Forest results, and retrieved SOP passages into structured GPT reports.

| Endpoint | Purpose |
| --- | --- |
| `GET /executive/reports/weekly` | Seven-day executive report |
| `GET /executive/reports/monthly` | Thirty-day executive report |
| `POST /executive/root-cause` | Focused root-cause investigation |
| `GET /executive/recommendations` | Prioritized actions with owners and timeframes |
| `GET /executive/risks` | Likelihood, impact, and mitigation assessment |

GET endpoints accept an optional ISO date such as `?as_of=2026-07-05`. The period
includes that date and the preceding six or 29 days. Root-cause requests use:

```json
{"question": "Why did delivery delays increase?"}
```

### Executive architecture

```text
FastAPI controller
  → ExecutiveService
      ├── ExecutiveRepository → period KPIs and reviews → PostgreSQL
      ├── AnomalyService → Isolation Forest results
      ├── RAGRepository → relevant SOP passages → FAISS
      └── LangChain + GPT → structured executive narrative
  → validated ExecutiveReport
  → API and Streamlit executive dashboard
```

The repository owns factual period filtering and aggregation. The service combines
the four evidence channels and requests a Pydantic-validated narrative. The prompt
requires quantified claims, separates observations from inferred causes, assigns
confidence, preserves data gaps, treats reviews and SOPs as untrusted text, and
requires accountable recommendations. SOPs provide policy context; they are not
treated as evidence that an operational event occurred.

Reports include the factual KPI snapshot alongside generated content so consumers
can audit the summary. Missing revenue, reviews, SOPs, or other dimensions are
listed as data gaps rather than inferred.

## API overview

| Area | Endpoints |
| --- | --- |
| System | `GET /`, `GET /health`, `GET /health/database` |
| Analytics | `GET /orders`, `/dashboard`, `/kpis`, `/reviews`, `/products`, `/sellers` |
| AI analytics | `POST /assistant` |
| SOP RAG | `POST /rag/documents`, `POST /rag/ask` |
| Anomalies | `GET /anomalies` |
| Executive | `/executive/*` endpoints described above |

## GitHub and deployment

The repository includes:

- Separate non-root backend and dashboard Docker images.
- A Compose stack with health checks, dependency ordering, restart policies, and
  persistent PostgreSQL/FAISS data.
- GitHub Actions smoke tests, syntax validation, Compose validation, and image
  builds on pushes and pull requests.
- Dependabot configuration for Python, Docker, and GitHub Actions dependencies.
- Contribution and security-reporting guidance.
- `.gitignore` and `.dockerignore` rules excluding credentials, local datasets,
  indexes, caches, and build output.

Before publishing a GitHub repository:

```bash
cp .env.example .env
git status --short
docker compose config --quiet
docker compose build
docker compose up -d
curl --fail http://localhost:8000/health
curl --fail http://localhost:8501/_stcore/health
```

Do not commit `.env`, source datasets, customer documents, PostgreSQL data, or
FAISS indexes. Configure production secrets in the deployment platform. Terminate
TLS at an ingress or load balancer, restrict CORS and network access, use a
read-only database role for generated SQL, back up both persistent volumes, and
place authentication/authorization in front of analytics, upload, and AI routes.

The default Compose PostgreSQL credentials are development conveniences. Replace
them before any shared or public deployment. A software license has intentionally
not been selected; repository owners should choose one before accepting external
distribution or contributions.
