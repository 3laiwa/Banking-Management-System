# ATM Banking System (CLI)

A modular Python CLI banking system backed by SQLite, featuring salted password hashing (`bcrypt`), atomic balance updates, rollback-safe transfers, transaction history, and automated `pytest` unit tests.

## Project Structure

```text
atm-banking-cli/
├── pyproject.toml
├── requirements.txt
├── .gitignore
├── README.md
├── src/
│   └── atm/
│       ├── __init__.py
│       ├── main.py
│       ├── database/
│       │   ├── __init__.py
│       │   └── database.py
│       ├── models/
│       │   ├── __init__.py
│       │   └── account.py
│       └── services/
│           ├── __init__.py
│           └── atm.py
└── tests/
    └── test_atm.py
```

## Setup & Run

```bash
python -m venv .venv
source .venv/bin/activate  # On Windows: .venv\Scripts\activate
pip install -r requirements.txt
PYTHONPATH=src python -m atm.main
```

## Run Tests

```bash
pytest
```

## Security & Reliability Highlights

- **Password hashing:** Salted `bcrypt` hashes; plaintext passwords are never stored.
- **SQL injection protection:** Parameterized queries across all DB operations.
- **Foreign keys & constraints:** `PRAGMA foreign_keys = ON`, `CHECK` constraints on balances/amounts, and indexed transaction queries.
- **Atomic transactions:** `BEGIN IMMEDIATE` + explicit `rollback()` on failures for deposits, withdrawals, and peer-to-peer transfers.
