# AI Usage - Data Quality Testing

## Approach
Testing was implemented in layers: first dbt schema tests for structural quality (nulls, uniqueness, accepted values, relationships), then custom SQL assertions for business rules. Failures were triaged from silver upstream standardization first, then validated end-to-end in gold.

---

## Session 1 - Silver schema test coverage

**Exact prompt used:**
Create `models/silver/schema.yml` with dbt tests for all 4 silver models and run `dbt test --select silver.*`.

**Files created or modified:**
- `models/silver/schema.yml` (created)

**Key decisions or assumptions made:**
- Added model-level tests for key constraints and accepted values.
- Included relationship checks across silver dependencies.

**What was accepted, modified, or rejected:**
- **Accepted:** Full schema test scaffolding for silver.
- **Modified:** Test definitions tuned to model grain and expected nullability.
- **Rejected:** None.

---

## Session 2 - Fix silver customer standardization failures

**Exact prompt used:**
Check high net worth segment standardization in `stg_customers`, fix failing tests (segment, null email, null `is_valid_email`), rerun tests to reach zero failures.

**Files created or modified:**
- `models/silver/stg_customers.sql` (modified)

**Key decisions or assumptions made:**
- Canonicalized segment values to uppercase normalized form (including `HIGHNETWORTH`).
- Replaced null/blank emails with `unknown@missing.com`.
- Forced `is_valid_email` to non-null boolean with fallback `false`.

**What was accepted, modified, or rejected:**
- **Accepted:** All three target fixes in `stg_customers`.
- **Modified:** Expression logic to guarantee non-null outputs.
- **Rejected:** None.

**Test results:**
- Rebuilt `stg_customers`.
- Full `dbt test` reached `PASS=81, ERROR=0`.

---

## Session 3 - Gold schema test coverage

**Exact prompt used:**
Create `models/gold/schema.yml` with dbt tests for all 5 gold models and run the tests.

**Files created or modified:**
- `models/gold/schema.yml` (created)

**Key decisions or assumptions made:**
- Added PK/FK-style checks via uniqueness and relationships.
- Used null-safe relationship conditions where surrogate keys can be unresolved.

**What was accepted, modified, or rejected:**
- **Accepted:** Gold schema test definitions for dimensions and facts.
- **Modified:** Relationship tests to avoid false positives from optional joins.
- **Rejected:** None.

---

## Session 4 - Custom SQL business-rule tests

**Exact prompt used:**
Create and run custom SQL tests: `assert_no_negative_balances.sql`, `assert_transaction_amount_not_zero.sql`, `assert_referential_integrity.sql`, `assert_valid_segments.sql`, `assert_month_end_balances_only.sql`.

**Files created or modified:**
- `tests/assert_no_negative_balances.sql`
- `tests/assert_transaction_amount_not_zero.sql`
- `tests/assert_referential_integrity.sql`
- `tests/assert_valid_segments.sql`
- `tests/assert_month_end_balances_only.sql`

**Key decisions or assumptions made:**
- Encoded business rules as failing-row SQL assertions.
- Kept tests aligned to model grain and dimensional joins.

**What was accepted, modified, or rejected:**
- **Accepted:** All five custom SQL tests and execution workflow.
- **Modified:** Query details to reflect active schema naming in DuckDB environment.
- **Rejected:** None.

---

## Consolidated Outcome

- dbt schema tests implemented for both silver and gold model layers.
- Custom SQL tests implemented for critical business and integrity rules.
- Final validation target achieved after silver customer fix: `PASS=81, ERROR=0`.
