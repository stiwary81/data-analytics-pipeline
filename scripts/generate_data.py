#!/usr/bin/env python3
"""Generate sample financial CSV datasets with realistic imperfections.

Upstream layout (under project ./data):
- data/CRM/customers.csv          (CRM)
- data/BANKING/accounts.csv       (BANKING)
- data/BANKING/account_balances.csv (BANKING)
- data/TRADING/transactions.csv   (TRADING)

Filenames match the case-study PDF (customers.csv, not customer.csv).
"""

from __future__ import annotations

import csv
import random
from collections import defaultdict
from dataclasses import dataclass
from datetime import datetime, timedelta
from pathlib import Path


# Project root .../data (this file lives in scripts/)
DATA_DIR = Path(__file__).resolve().parent.parent / "data"
DIR_CRM = DATA_DIR / "CRM"
DIR_BANKING = DATA_DIR / "BANKING"
DIR_TRADING = DATA_DIR / "TRADING"
RANDOM_SEED = 42


@dataclass
class Customer:
    customer_id: str
    first_name: str
    last_name: str
    email: str
    segment: str
    date_of_birth: str
    created_at: str


@dataclass
class Account:
    account_id: str
    customer_id: str
    account_type: str
    open_date: str
    status: str
    currency: str


def random_date(start: datetime, end: datetime) -> datetime:
    """Return a random datetime between start and end."""
    delta = end - start
    return start + timedelta(seconds=random.randint(0, int(delta.total_seconds())))


def generate_customers(num_customers: int = 60) -> list[Customer]:
    first_names = [
        "John",
        "Maria",
        "Anil",
        "Susan",
        "Robert",
        "Fatima",
        "David",
        "Priya",
        "Michael",
        "Elena",
        "James",
        "Aisha",
        "Carlos",
        "Nina",
        "William",
    ]
    last_names = [
        "Smith",
        "Garcia",
        "Patel",
        "Lee",
        "Brown",
        "Khan",
        "Chen",
        "Miller",
        "Davis",
        "Wilson",
        "Martinez",
        "Anderson",
        "Thomas",
        "Jackson",
        "White",
    ]
    segments = ["Retail", "HighNetWorth", "Institutional"]

    shared_created_at = "2023-05-07T08:11:40Z"  # Intentional shared timestamps.
    customers: list[Customer] = []

    for i in range(1, num_customers + 1):
        customer_id = f"C{i:04d}"
        fn = random.choice(first_names)
        ln = random.choice(last_names)
        segment = random.choices(segments, weights=[0.75, 0.18, 0.07], k=1)[0]

        dob = random_date(datetime(1955, 1, 1), datetime(2002, 12, 31)).strftime("%Y-%m-%d")
        created_at = (
            shared_created_at
            if i % 9 == 0
            else random_date(datetime(2019, 1, 1), datetime(2024, 3, 31)).strftime(
                "%Y-%m-%dT%H:%M:%SZ"
            )
        )

        email = f"{fn.lower()}.{ln.lower()}{i}@email.com"
        if i % 13 == 0:
            email = ""  # Intentional missing email.

        customers.append(
            Customer(
                customer_id=customer_id,
                first_name=fn,
                last_name=ln,
                email=email,
                segment=segment,
                date_of_birth=dob,
                created_at=created_at,
            )
        )

    return customers


def generate_accounts(customers: list[Customer]) -> list[Account]:
    account_types = ["Brokerage", "Retirement", "Institutional"]
    statuses = ["ACTIVE", "CLOSED"]
    currencies = ["USD", "USD", "USD", "EUR"]  # Mostly USD with a few EUR rows.

    accounts: list[Account] = []
    account_counter = 1001

    for customer in customers:
        min_accts, max_accts = (1, 3) if customer.segment != "Institutional" else (1, 2)
        n_accounts = random.randint(min_accts, max_accts)

        # Ensure some customers have multiple accounts.
        if int(customer.customer_id[1:]) % 7 == 0:
            n_accounts = max(n_accounts, 2)

        for _ in range(n_accounts):
            status = random.choices(statuses, weights=[0.86, 0.14], k=1)[0]
            account_type = (
                "Institutional" if customer.segment == "Institutional" else random.choice(account_types[:2])
            )
            open_date = random_date(datetime(2010, 1, 1), datetime(2024, 1, 31)).strftime("%Y-%m-%d")

            accounts.append(
                Account(
                    account_id=f"A{account_counter}",
                    customer_id=customer.customer_id,
                    account_type=account_type,
                    open_date=open_date,
                    status=status,
                    currency=random.choice(currencies),
                )
            )
            account_counter += 1

    return accounts


def generate_transactions(accounts: list[Account], max_per_account: int = 14) -> list[dict[str, str]]:
    transaction_types = ["BUY", "SELL", "DIVIDEND", "CONTRIBUTION", "FEE", "WITHDRAWAL"]
    securities = ["AAPL", "MSFT", "TSLA", "NVDA", "GOOGL", "AMZN", "VTI", "BND", "VOO"]
    start = datetime(2023, 12, 1)
    end = datetime(2024, 3, 31)

    rows: list[dict[str, str]] = []
    tx_counter = 1

    for account in accounts:
        n_txs = random.randint(4, max_per_account)
        # Closed accounts can still have activity (intentional data quality signal).
        if account.status == "CLOSED":
            n_txs = random.randint(1, 6)

        for _ in range(n_txs):
            tx_type = random.choice(transaction_types)
            ts = random_date(start, end)

            # Intentional mixed timestamp formats.
            if random.random() < 0.18:
                transaction_ts = ts.strftime("%Y/%m/%d %H:%M")
            else:
                transaction_ts = ts.strftime("%Y-%m-%dT%H:%M:%SZ")

            if tx_type in {"BUY", "CONTRIBUTION"}:
                amount_val = round(random.uniform(250, 15000), 2)
            elif tx_type in {"SELL", "WITHDRAWAL", "FEE"}:
                amount_val = round(-random.uniform(20, 9000), 2)
            else:  # DIVIDEND
                amount_val = round(random.uniform(5, 500), 2)

            # Intentional amount imperfection: occasional SELL with positive amount.
            if tx_type == "SELL" and random.random() < 0.05:
                amount_val = abs(amount_val)

            security_id = random.choice(securities)
            if tx_type in {"CONTRIBUTION", "WITHDRAWAL", "FEE"}:
                security_id = ""
            elif random.random() < 0.06:
                security_id = ""  # Intentional missing security_id.

            description = f"{tx_type.title()} transaction"
            if security_id:
                description = f"{security_id} {tx_type.title()}"

            rows.append(
                {
                    "transaction_id": f"T{tx_counter:05d}",
                    "account_id": account.account_id,
                    "transaction_ts": transaction_ts,
                    "transaction_type": tx_type,
                    "amount": f"{amount_val:.2f}",
                    "security_id": security_id,
                    "description": description,
                }
            )
            tx_counter += 1

    # Intentional duplicate transactions.
    duplicate_count = max(3, len(rows) // 40)
    duplicate_indices = random.sample(range(len(rows)), k=duplicate_count)
    for idx in duplicate_indices:
        dup = rows[idx].copy()
        dup["transaction_id"] = f"T{tx_counter:05d}"
        tx_counter += 1
        rows.append(dup)

    random.shuffle(rows)
    return rows


def generate_account_balances(
    accounts: list[Account], transactions: list[dict[str, str]]
) -> list[dict[str, str]]:
    target_dates = ["2023-12-31", "2024-01-31", "2024-02-29", "2024-03-31"]
    by_account: dict[str, float] = defaultdict(float)

    for tx in transactions:
        amount = float(tx["amount"])
        by_account[tx["account_id"]] += amount

    rows: list[dict[str, str]] = []
    for account in accounts:
        running_balance = max(0.0, round(by_account[account.account_id] * random.uniform(0.65, 1.15), 2))
        for bal_date in target_dates:
            # Closed accounts tend toward zero balances.
            if account.status == "CLOSED" and bal_date >= "2024-02-29":
                ending_balance = 0.0
            else:
                drift = random.uniform(-800, 1400)
                running_balance = max(0.0, round(running_balance + drift, 2))
                ending_balance = running_balance

            rows.append(
                {
                    "account_id": account.account_id,
                    "balance_date": bal_date,
                    "ending_balance": f"{ending_balance:.2f}",
                }
            )

    return rows


def write_csv(path: Path, headers: list[str], rows: list[dict[str, str]]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=headers)
        writer.writeheader()
        writer.writerows(rows)


def main() -> None:
    random.seed(RANDOM_SEED)
    for d in (DIR_CRM, DIR_BANKING, DIR_TRADING):
        d.mkdir(parents=True, exist_ok=True)

    customers = generate_customers()
    accounts = generate_accounts(customers)
    transactions = generate_transactions(accounts)
    account_balances = generate_account_balances(accounts, transactions)

    write_csv(
        DIR_CRM / "customers.csv",
        [
            "customer_id",
            "first_name",
            "last_name",
            "email",
            "segment",
            "date_of_birth",
            "created_at",
        ],
        [c.__dict__ for c in customers],
    )

    write_csv(
        DIR_BANKING / "accounts.csv",
        [
            "account_id",
            "customer_id",
            "account_type",
            "open_date",
            "status",
            "currency",
        ],
        [a.__dict__ for a in accounts],
    )

    write_csv(
        DIR_TRADING / "transactions.csv",
        [
            "transaction_id",
            "account_id",
            "transaction_ts",
            "transaction_type",
            "amount",
            "security_id",
            "description",
        ],
        transactions,
    )

    write_csv(
        DIR_BANKING / "account_balances.csv",
        ["account_id", "balance_date", "ending_balance"],
        account_balances,
    )

    print("Generated:")
    print(f"- {DIR_CRM / 'customers.csv'} ({len(customers)} rows)")
    print(f"- {DIR_BANKING / 'accounts.csv'} ({len(accounts)} rows)")
    print(f"- {DIR_TRADING / 'transactions.csv'} ({len(transactions)} rows)")
    print(f"- {DIR_BANKING / 'account_balances.csv'} ({len(account_balances)} rows)")


if __name__ == "__main__":
    main()
