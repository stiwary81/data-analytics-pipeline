"""Load CSV sources into DuckDB bronze layer (idempotent)."""

import argparse
from datetime import date
from pathlib import Path

import duckdb

ROOT = Path(__file__).resolve().parent.parent
DB_PATH = ROOT / "warehouse.duckdb"
DATA = ROOT / "data"

FEED_CONTRACT_SEED = (
    (
        "CRM",
        "customers.csv",
        "DAILY",
        "customer_id,first_name,last_name,email,segment,date_of_birth,created_at",
        True,
        "crm-dataops@company.com",
    ),
    (
        "BANKING",
        "accounts.csv",
        "DAILY",
        "account_id,customer_id,account_type,open_date,status,currency",
        True,
        "banking-dataops@company.com",
    ),
    (
        "BANKING",
        "account_balances.csv",
        "MONTHLY",
        "account_id,balance_date,ending_balance",
        True,
        "banking-dataops@company.com",
    ),
    (
        "TRADING",
        "transactions.csv",
        "DAILY",
        "transaction_id,account_id,transaction_ts,transaction_type,amount,security_id,description",
        True,
        "trading-dataops@company.com",
    ),
)

RAW_TABLE_BY_FILE = {
    "customers.csv": "bronze.raw_customers",
    "accounts.csv": "bronze.raw_accounts",
    "account_balances.csv": "bronze.raw_account_balances",
    "transactions.csv": "bronze.raw_transactions",
}


def _sql_path_literal(path: Path) -> str:
    return path.as_posix().replace("'", "''")


def _read_csv_column_names(conn: duckdb.DuckDBPyConnection, csv_path: Path) -> list[str]:
    try:
        path_sql = _sql_path_literal(csv_path)
        result = conn.execute(f"SELECT * FROM read_csv_auto('{path_sql}') LIMIT 0")
        return [d[0] for d in result.description]
    except Exception:
        return []


def _split_headers(header_csv: str) -> list[str]:
    return [h.strip() for h in header_csv.split(",")]


def _should_run_frequency(
    conn: duckdb.DuckDBPyConnection, expected_frequency: str, business_date: date
) -> tuple[bool, str]:
    frequency = expected_frequency.strip().upper()
    if frequency == "DAILY":
        return True, ""
    if frequency == "MONTHLY":
        is_month_end = conn.execute(
            "SELECT ?::DATE = last_day(?::DATE)",
            [business_date.isoformat(), business_date.isoformat()],
        ).fetchone()[0]
        if is_month_end:
            return True, ""
        return False, f"Skipped: MONTHLY feed runs only on month-end business_date ({business_date})"
    if frequency == "ON_DEMAND":
        return False, "Skipped: ON_DEMAND feed requires manual trigger"
    return False, f"Skipped: Unsupported expected_frequency '{expected_frequency}'"


def _table_has_column(
    conn: duckdb.DuckDBPyConnection, table_name: str, column_name: str
) -> bool:
    rows = conn.execute(f"PRAGMA table_info('{table_name}')").fetchall()
    return any(row[1] == column_name for row in rows)


def _ensure_feed_contract(conn: duckdb.DuckDBPyConnection) -> None:
    conn.execute("CREATE SEQUENCE IF NOT EXISTS bronze.feed_contract_id_seq START 1")
    conn.execute(
        """
        CREATE TABLE IF NOT EXISTS bronze.feed_contract (
            feed_id BIGINT PRIMARY KEY DEFAULT nextval('bronze.feed_contract_id_seq'),
            source_system VARCHAR NOT NULL,
            file_name VARCHAR NOT NULL,
            expected_frequency VARCHAR NOT NULL,
            expected_columns VARCHAR NOT NULL,
            is_active BOOLEAN NOT NULL,
            owner_contact VARCHAR NOT NULL
        )
        """
    )
    for source_system, file_name, expected_frequency, expected_columns, is_active, owner_contact in FEED_CONTRACT_SEED:
        conn.execute(
            """
            INSERT INTO bronze.feed_contract (
                source_system,
                file_name,
                expected_frequency,
                expected_columns,
                is_active,
                owner_contact
            )
            SELECT ?, ?, ?, ?, ?, ?
            WHERE NOT EXISTS (
                SELECT 1
                FROM bronze.feed_contract
                WHERE source_system = ?
                  AND file_name = ?
            )
            """,
            [
                source_system,
                file_name,
                expected_frequency,
                expected_columns,
                is_active,
                owner_contact,
                source_system,
                file_name,
            ],
        )


def _ensure_processing_log(conn: duckdb.DuckDBPyConnection) -> None:
    conn.execute(
        "CREATE SEQUENCE IF NOT EXISTS bronze.pipeline_processing_log_id_seq START 1"
    )
    conn.execute(
        """
        CREATE TABLE IF NOT EXISTS bronze.pipeline_processing_log (
            log_id BIGINT PRIMARY KEY DEFAULT nextval('bronze.pipeline_processing_log_id_seq'),
            feed_id BIGINT,
            business_date DATE,
            source_system VARCHAR NOT NULL,
            file_name VARCHAR NOT NULL,
            file_path VARCHAR NOT NULL,
            expected_headers VARCHAR NOT NULL,
            actual_headers VARCHAR NOT NULL,
            headers_match BOOLEAN NOT NULL,
            row_count BIGINT NOT NULL,
            load_timestamp TIMESTAMP NOT NULL,
            load_status VARCHAR NOT NULL,
            error_message VARCHAR
        )
        """
    )
    if not _table_has_column(conn, "bronze.pipeline_processing_log", "feed_id"):
        conn.execute("ALTER TABLE bronze.pipeline_processing_log ADD COLUMN feed_id BIGINT")
    if not _table_has_column(conn, "bronze.pipeline_processing_log", "business_date"):
        conn.execute("ALTER TABLE bronze.pipeline_processing_log ADD COLUMN business_date DATE")


def _ensure_raw_table(
    conn: duckdb.DuckDBPyConnection, table_name: str, csv_file: Path, business_date: date
) -> None:
    path_sql = _sql_path_literal(csv_file)
    conn.execute(
        f"CREATE TABLE IF NOT EXISTS {table_name} AS "
        f"SELECT *, '{business_date.isoformat()}'::DATE AS business_date "
        f"FROM read_csv_auto('{path_sql}') LIMIT 0"
    )
    if not _table_has_column(conn, table_name, "business_date"):
        conn.execute(f"ALTER TABLE {table_name} ADD COLUMN business_date DATE")


def _insert_log_row(
    conn: duckdb.DuckDBPyConnection,
    *,
    feed_id: int,
    business_date: date,
    source_system: str,
    file_name: str,
    file_path: str,
    expected_headers: str,
    actual_headers: str,
    headers_match: bool,
    row_count: int,
    load_status: str,
    error_message: str | None,
) -> None:
    conn.execute(
        """
        INSERT INTO bronze.pipeline_processing_log (
            feed_id,
            business_date,
            source_system,
            file_name,
            file_path,
            expected_headers,
            actual_headers,
            headers_match,
            row_count,
            load_timestamp,
            load_status,
            error_message
        )
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, CURRENT_TIMESTAMP, ?, ?)
        """,
        [
            feed_id,
            business_date.isoformat(),
            source_system,
            file_name,
            file_path,
            expected_headers,
            actual_headers,
            headers_match,
            row_count,
            load_status,
            error_message,
        ],
    )


def _print_log_table(conn: duckdb.DuckDBPyConnection) -> None:
    result = conn.execute(
        "SELECT * FROM bronze.pipeline_processing_log ORDER BY log_id"
    )
    rows = result.fetchall()
    col_names = [d[0] for d in result.description]
    print("\nbronze.pipeline_processing_log:")
    print("\t".join(col_names))
    for row in rows:
        print("\t".join("" if v is None else str(v) for v in row))


def _parse_business_date() -> date:
    parser = argparse.ArgumentParser(description="Load CSV feeds into bronze DuckDB tables.")
    parser.add_argument(
        "--business-date",
        dest="business_date",
        default=date.today().isoformat(),
        help="Business date in YYYY-MM-DD format (defaults to today).",
    )
    args = parser.parse_args()
    try:
        return date.fromisoformat(args.business_date)
    except ValueError as exc:
        raise SystemExit(f"Invalid --business-date '{args.business_date}'. Expected YYYY-MM-DD.") from exc


def main() -> None:
    business_date = _parse_business_date()
    conn: duckdb.DuckDBPyConnection | None = None
    try:
        conn = duckdb.connect(DB_PATH.as_posix())
    except Exception as exc:
        print(f"Failed to open database {DB_PATH}: {exc}")
        raise

    any_failed = False
    try:
        try:
            conn.execute("CREATE SCHEMA IF NOT EXISTS bronze")
        except Exception as exc:
            print(f"Failed to create schema bronze: {exc}")
            raise

        try:
            _ensure_feed_contract(conn)
        except Exception as exc:
            print(f"Failed to create/seed bronze.feed_contract: {exc}")
            raise

        try:
            _ensure_processing_log(conn)
        except Exception as exc:
            print(f"Failed to create bronze.pipeline_processing_log: {exc}")
            raise

        active_feeds = conn.execute(
            """
            SELECT feed_id, source_system, file_name, expected_frequency, expected_columns
            FROM bronze.feed_contract
            WHERE is_active = TRUE
            ORDER BY feed_id
            """
        ).fetchall()

        for feed_id, source_system, file_name, expected_frequency, expected_headers in active_feeds:
            table_name = RAW_TABLE_BY_FILE.get(file_name)
            if table_name is None:
                print(f"Skipping feed_id={feed_id} due to unknown file_name: {file_name}")
                continue

            csv_file = DATA / source_system / file_name
            file_path = csv_file.resolve().as_posix()

            expected_cols = _split_headers(expected_headers)
            actual_cols = _read_csv_column_names(conn, csv_file)
            actual_headers = ",".join(actual_cols)
            headers_match = bool(actual_cols) and (expected_cols == actual_cols)

            load_error: str | None = None
            row_count = 0
            load_status = "SUCCESS"
            should_run, skip_reason = _should_run_frequency(
                conn, expected_frequency, business_date
            )

            if not should_run:
                load_status = "SKIPPED"
                load_error = skip_reason
                print(f"{table_name}: {skip_reason}")
            else:
                try:
                    if not csv_file.is_file():
                        raise FileNotFoundError(f"Missing CSV: {csv_file}")
                    _ensure_raw_table(conn, table_name, csv_file, business_date)
                    path_sql = _sql_path_literal(csv_file)
                    conn.execute(
                        f"DELETE FROM {table_name} "
                        f"WHERE business_date = '{business_date.isoformat()}'::DATE"
                    )
                    conn.execute(
                        f"INSERT INTO {table_name} "
                        f"SELECT *, '{business_date.isoformat()}'::DATE AS business_date "
                        f"FROM read_csv_auto('{path_sql}')"
                    )
                    row_count = conn.execute(
                        f"SELECT COUNT(*) FROM {table_name} "
                        f"WHERE business_date = '{business_date.isoformat()}'::DATE"
                    ).fetchone()[0]
                    print(f"{table_name}: {row_count} rows for business_date={business_date}")
                except Exception as exc:
                    load_status = "FAILED"
                    load_error = str(exc)
                    any_failed = True
                    print(f"Error loading {table_name} from {csv_file}: {exc}")

            try:
                _insert_log_row(
                    conn,
                    feed_id=feed_id,
                    business_date=business_date,
                    source_system=source_system,
                    file_name=file_name,
                    file_path=file_path,
                    expected_headers=expected_headers,
                    actual_headers=actual_headers,
                    headers_match=headers_match,
                    row_count=row_count,
                    load_status=load_status,
                    error_message=load_error,
                )
            except Exception as exc:
                print(f"Failed to write pipeline log for {file_name}: {exc}")
                raise

        _print_log_table(conn)
        print("\nIngest complete.")
    finally:
        if conn is not None:
            conn.close()

    if any_failed:
        raise SystemExit(1)


if __name__ == "__main__":
    main()
