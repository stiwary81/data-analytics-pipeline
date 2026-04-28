# AI Usage

## Tool Used
I used Cursor AI assistant (GPT/Codex model) to co-design and implement the pipeline locally with Python, DuckDB, dbt-core, and SQL.

## How AI Helped (Concrete Examples)

### Example 1 - Bronze ingestion and idempotency
- **Prompt used:** “Create `scripts/ingest.py` to load 4 CSVs into DuckDB bronze tables, idempotent, with row counts and error handling.”
- **How AI output helped:** Produced a working ingestion script with schema/table creation, reusable helpers, and rerunnable load behavior.
- **What I modified or rejected:** I modified logic to use `business_date` + `DELETE/INSERT` and added frequency-aware feed skipping (`MONTHLY` on month-end only).

### Example 2 - Silver data standardization fixes
- **Prompt used:** “Fix `stg_customers` test failures: segment standardization, null emails, null `is_valid_email`.”
- **How AI output helped:** Identified root-cause rows and proposed canonicalization logic for segment/email/boolean flags.
- **What I modified or rejected:** I modified the final expression strategy to enforce non-null outputs and strict uppercase segment normalization (`HIGHNETWORTH`, etc.).

### Example 3 - Gold model design and quality enforcement
- **Prompt used:** “Build Kimball-style gold models (`dim_*`, `fct_*`) with grain/comments and incremental facts.”
- **How AI output helped:** Drafted dimensional/fact SQL models, key joins, and incremental merge configs that supported required analytics.
- **What I modified or rejected:** I modified join/cast details for DuckDB compatibility and preserved left joins so facts are not dropped on missing dimension lookups.

### Example 4 - Documentation and presentation readiness
- **Prompt used:** “Add `dbt docs generate/serve` output and data-contract versioning workflow, then polish README for submission.”
- **How AI output helped:** Generated runnable docs commands, contract versioning structure, and a demo checklist.
- **What I modified or rejected:** I modified docs serving to use `--target-path docs` consistently (to avoid `catalog.json` 404) and standardized presentation flow.

## Summary of AI Collaboration
- AI accelerated implementation and troubleshooting across ingest, modeling, testing, and documentation.
- I did not accept output blindly: I iteratively adjusted SQL, schema paths, and run commands based on runtime behavior and test results.
- Final validation evidence: `dbt run` silver/gold successful and `dbt test` `PASS=81, ERROR=0`.
