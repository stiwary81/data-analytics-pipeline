# Data Analytics Pipeline (DuckDB + dbt)

## 1) Project Overview and Architecture

This project implements a local analytics pipeline for multi-domain financial data using:

- **DuckDB** as the warehouse (`warehouse.duckdb`)
- **Python ingestion** (`scripts/ingest.py`) for bronze loading and feed governance
- **dbt** (root project) for silver/gold transformations and testing

### High-level flow

1. **Raw CSV sources**
   - `data/CRM/customers.csv`
   - `data/BANKING/accounts.csv`
   - `data/BANKING/account_balances.csv`
   - `data/TRADING/transactions.csv`
2. **Bronze layer (DuckDB schema: `bronze`)**
   - Raw ingestion tables: `raw_customers`, `raw_accounts`, `raw_transactions`, `raw_account_balances`
   - Metadata/control:
     - `feed_contract` (active feeds + frequency + owners)
     - `pipeline_processing_log` (load status, headers validation, feed_id, business_date)
3. **Silver layer (`main_silver` in current target)**
   - Standardization, typing, deduping, quality flags
4. **Gold layer (`main_gold` in current target)**
   - Kimball-style dimensions/facts for reporting and analytics

## 2) How to Run the Pipeline Locally

### Prerequisites

- Python 3.11+
- `duckdb` Python package
- `dbt-duckdb`

### Setup

From project root:

```bash
pip install duckdb dbt-duckdb
```

### Ingestion (Bronze)

Run with explicit business date (recommended):

```bash
python scripts/ingest.py --business-date 2024-01-31
```

Or default to today:

```bash
python scripts/ingest.py
```

Behavior:
- Creates/seeds `bronze.feed_contract` if missing
- Loads only `is_active = true` feeds
- Applies frequency rules (e.g., monthly feeds skip on non-month-end business_date)
- Performs delete+insert by business_date (idempotent for same date)
- Logs each attempt in `bronze.pipeline_processing_log`

### dbt Models

Run silver:

```bash
dbt run --project-dir . --profiles-dir . --select "silver.*"
```

Run gold:

```bash
dbt run --project-dir . --profiles-dir . --select "gold.*"
```

### dbt Tests

Run silver tests:

```bash
dbt test --project-dir . --profiles-dir . --select "silver.*"
```

Run gold tests:

```bash
dbt test --project-dir . --profiles-dir . --select "gold.*"
```

Run custom SQL tests:

```bash
dbt test --project-dir . --profiles-dir . --select "path:tests/assert_*"
```

## 3) Key Design Decisions

- **Feed-contract-driven ingestion**: ingestion reads active feeds from `bronze.feed_contract` instead of hardcoded loop control.
- **Business-date-aware loads**: each raw table stores `business_date`; reruns for same date replace data via delete+insert.
- **Operational observability**: `pipeline_processing_log` records feed_id, business_date, header checks, status, and errors.
- **Frequency-based execution**: `DAILY` / `MONTHLY` / `ON_DEMAND` behavior enforced at ingestion time.
- **Kimball gold model**: `dim_date`, `dim_customers`, `dim_accounts`, `fct_transactions`, `fct_account_balances`.

## 4) Assumptions and Tradeoffs

- **SCD approach**: customer/account dimensions are modeled as current-state SCD-like tables; production version should use dbt snapshots for full SCD2 history.
- **Surrogate keys**: MD5-based surrogate keys are used for portability and speed of implementation; large-scale production workloads may benefit from integer surrogate keys.
- **Month-end balances**: `account_balances` is treated as periodic snapshot input; non-month-end behavior is handled by feed frequency controls.
- **Fact joins**: facts use left joins to dimensions so no transactional records are lost if a lookup is unresolved.

## 5) Data Quality Approach

Quality controls are layered:

1. **Ingestion-time controls**
   - File existence checks
   - Header comparison (`expected_headers` vs `actual_headers`)
   - Structured logging for SUCCESS/FAILED/SKIPPED
2. **Silver dbt schema tests**
   - `not_null`, `unique`, `relationships`, `accepted_values`
3. **Gold dbt schema tests**
   - Dimension key uniqueness/not-null checks
   - Fact FK relationship checks (null-safe where appropriate)
   - Accepted-values checks for boolean and domain fields
4. **Custom SQL assertions (`tests`)**
   - no negative balances
   - non-zero transaction amounts
   - referential integrity checks
   - valid segment enforcement
   - month-end balances only

## 6) Documentation Site Output (`dbt docs`)

Generate docs artifacts into `docs/`:

```bash
dbt docs generate --project-dir . --profiles-dir . --target-path docs
```

Serve the local docs site from `docs/`:

```bash
dbt docs serve --project-dir . --profiles-dir . --target-path docs --port 8081
```

Expected output artifacts are written under `docs/`:
- `docs/manifest.json`
- `docs/catalog.json`
- `docs/index.html`

Open `http://localhost:8081` to browse:
- model lineage graph
- column-level metadata
- test coverage and descriptions

## 7) Data Contract Versioning Workflow

Contract files are versioned in-repo under:
- `contracts/feed_contract/v<MAJOR>.<MINOR>.<PATCH>.yml`

Current baseline:
- `contracts/feed_contract/v1.0.0.yml`

Versioning policy:
- **MAJOR**: breaking schema/semantic change (drop/rename column, datatype break, meaning change)
- **MINOR**: backward-compatible additions (new optional field, new feed metadata)
- **PATCH**: non-breaking documentation/constraint correction

Change workflow:
1. Propose contract change in a feature branch by adding/updating a versioned file.
2. Add rationale and migration notes in the contract changelog section.
3. Run validation gate:
   - `python scripts/ingest.py --business-date <date>`
   - `dbt run --project-dir . --profiles-dir .`
   - `dbt test --project-dir . --profiles-dir .`
4. Open PR with impact summary:
   - affected feeds/tables
   - backward-compatibility decision
   - rollout plan (if breaking)
5. Merge and release using semantic version tag matching the contract version.

Breaking-change rollout guidance:
- support dual-read/dual-write window where feasible
- communicate cutover date to downstream consumers
- archive superseded contract versions; do not delete historical versions

## 8) Demo Flow (5 minutes)

1. Run ingestion for a fixed date:
   - `python scripts/ingest.py --business-date 2024-01-31`
2. Build silver and gold:
   - `dbt run --project-dir . --profiles-dir . --select "silver.*"`
   - `dbt run --project-dir . --profiles-dir . --select "gold.*"`
3. Validate quality:
   - `dbt test --project-dir . --profiles-dir .`
4. Open docs lineage:
   - `dbt docs generate --project-dir . --profiles-dir . --target-path docs`
   - `dbt docs serve --project-dir . --profiles-dir . --target-path docs --port 8081`
5. Show one analytics output (AUM by segment/month) from gold facts/dims.

## 9) Submission Checklist

- Include project root with:
  - `scripts/`, `models/`, `tests/`, `contracts/`, `data/`, `README.md`, `AI_USAGE.md`
- Ensure local reproducibility by rerunning:
  - ingestion, `dbt run`, `dbt test`, `dbt docs generate`
- Package for submission:

```bash
cd ..
zip -r data-analytics-pipeline-submission.zip data-analytics-pipeline \
  -x "data-analytics-pipeline/target/*" "data-analytics-pipeline/__pycache__/*"
```

## 10) What I Would Improve With More Time

- Parameterize business date globally in dbt (via vars/macros) instead of fixed literals in model SQL.
- Add dbt snapshots for true SCD Type 2 history management (customers/accounts).
- Add CI automation (dbt build/test in pipeline) and environment-specific profiles.
- Add source freshness checks and anomaly tests (volume drift, null spikes, distribution shifts).
- Harden incremental performance (partitioning/clustering strategy, larger-volume benchmarks).