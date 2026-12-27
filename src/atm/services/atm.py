from pathlib import Path
import sqlite3
import bcrypt

from atm.database.database import DEFAULT_DB_PATH, get_connection
from atm.models.account import Account, Transaction


class ATMError(Exception):
    """Base exception for ATM domain errors."""


class InvalidInputError(ATMError):
    """Raised when user input fails validation."""


class UserExistsError(ATMError):
    """Raised when attempting to register an existing username."""


class InsufficientFundsError(ATMError):
    """Raised when an account lacks sufficient balance."""


def _validate_credentials(username: str, password: str) -> tuple[str, str]:
    clean_username = username.strip()
    if len(clean_username) < 3 or len(clean_username) > 32:
        raise InvalidInputError("Username must be between 3 and 32 characters.")
    if len(password) < 6:
        raise InvalidInputError("Password must be at least 6 characters.")
    return clean_username, password


def _validate_amount(amount: float) -> float:
    if isinstance(amount, bool) or not isinstance(amount, (int, float)):
        raise InvalidInputError("Amount must be a valid number.")
    value = round(float(amount), 2)
    if value <= 0:
        raise InvalidInputError("Amount must be greater than zero.")
    return value


def create_account(
    username: str,
    password: str,
    db_path: str | Path = DEFAULT_DB_PATH,
) -> int:
    clean_username, clean_password = _validate_credentials(username, password)
    password_hash = bcrypt.hashpw(clean_password.encode("utf-8"), bcrypt.gensalt()).decode("utf-8")

    conn = get_connection(db_path)
    try:
        cursor = conn.execute(
            "INSERT INTO accounts (username, password_hash, balance) VALUES (?, ?, 0.0)",
            (clean_username, password_hash),
        )
        conn.commit()
        return int(cursor.lastrowid)
    except sqlite3.IntegrityError as exc:
        conn.rollback()
        raise UserExistsError("Username already exists.") from exc
    finally:
        conn.close()


def login(
    username: str,
    password: str,
    db_path: str | Path = DEFAULT_DB_PATH,
) -> int | None:
    clean_username = username.strip()
    conn = get_connection(db_path)
    try:
        row = conn.execute(
            "SELECT id, password_hash FROM accounts WHERE username = ?",
            (clean_username,),
        ).fetchone()
    finally:
        conn.close()

    if not row:
        return None

    stored_hash = row["password_hash"]
    hash_bytes = stored_hash.encode("utf-8") if isinstance(stored_hash, str) else stored_hash
    if bcrypt.checkpw(password.encode("utf-8"), hash_bytes):
        return int(row["id"])
    return None


def get_account(
    account_id: int,
    db_path: str | Path = DEFAULT_DB_PATH,
) -> Account | None:
    conn = get_connection(db_path)
    try:
        row = conn.execute(
            "SELECT id, username, balance FROM accounts WHERE id = ?",
            (account_id,),
        ).fetchone()
    finally:
        conn.close()

    if not row:
        return None
    return Account(id=row["id"], username=row["username"], balance=float(row["balance"]))


def get_balance(
    account_id: int,
    db_path: str | Path = DEFAULT_DB_PATH,
) -> float | None:
    account = get_account(account_id, db_path=db_path)
    return account.balance if account else None


def deposit(
    account_id: int,
    amount: float,
    db_path: str | Path = DEFAULT_DB_PATH,
) -> float:
    value = _validate_amount(amount)
    conn = get_connection(db_path)
    try:
        conn.execute("BEGIN IMMEDIATE")
        cur = conn.execute(
            "UPDATE accounts SET balance = ROUND(balance + ?, 2) WHERE id = ?",
            (value, account_id),
        )
        if cur.rowcount == 0:
            conn.rollback()
            raise InvalidInputError("Account not found.")

        conn.execute(
            """
            INSERT INTO transactions (account_id, transaction_type, amount)
            VALUES (?, 'DEPOSIT', ?)
            """,
            (account_id, value),
        )
        conn.commit()
        new_balance = conn.execute(
            "SELECT balance FROM accounts WHERE id = ?",
            (account_id,),
        ).fetchone()["balance"]
        return float(new_balance)
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()


def withdraw(
    account_id: int,
    amount: float,
    db_path: str | Path = DEFAULT_DB_PATH,
) -> float:
    value = _validate_amount(amount)
    conn = get_connection(db_path)
    try:
        conn.execute("BEGIN IMMEDIATE")
        cur = conn.execute(
            """
            UPDATE accounts
            SET balance = ROUND(balance - ?, 2)
            WHERE id = ? AND balance >= ?
            """,
            (value, account_id, value),
        )
        if cur.rowcount == 0:
            conn.rollback()
            raise InsufficientFundsError("Insufficient balance or account not found.")

        conn.execute(
            """
            INSERT INTO transactions (account_id, transaction_type, amount)
            VALUES (?, 'WITHDRAWAL', ?)
            """,
            (account_id, value),
        )
        conn.commit()
        new_balance = conn.execute(
            "SELECT balance FROM accounts WHERE id = ?",
            (account_id,),
        ).fetchone()["balance"]
        return float(new_balance)
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()


def transfer(
    sender_account_id: int,
    recipient_username: str,
    amount: float,
    db_path: str | Path = DEFAULT_DB_PATH,
) -> float:
    value = _validate_amount(amount)
    clean_recipient = recipient_username.strip()
    if not clean_recipient:
        raise InvalidInputError("Recipient username is required.")

    conn = get_connection(db_path)
    try:
        conn.execute("BEGIN IMMEDIATE")
        sender = conn.execute(
            "SELECT id, username, balance FROM accounts WHERE id = ?",
            (sender_account_id,),
        ).fetchone()
        recipient = conn.execute(
            "SELECT id, username FROM accounts WHERE username = ?",
            (clean_recipient,),
        ).fetchone()

        if not sender or not recipient:
            conn.rollback()
            raise InvalidInputError("Sender or recipient account not found.")
        if sender["id"] == recipient["id"]:
            conn.rollback()
            raise InvalidInputError("Cannot transfer to the same account.")

        cur = conn.execute(
            """
            UPDATE accounts
            SET balance = ROUND(balance - ?, 2)
            WHERE id = ? AND balance >= ?
            """,
            (value, sender["id"], value),
        )
        if cur.rowcount == 0:
            conn.rollback()
            raise InsufficientFundsError("Insufficient balance for transfer.")

        conn.execute(
            "UPDATE accounts SET balance = ROUND(balance + ?, 2) WHERE id = ?",
            (value, recipient["id"]),
        )

        conn.execute(
            """
            INSERT INTO transactions (account_id, transaction_type, amount, counterparty_username)
            VALUES (?, 'TRANSFER_OUT', ?, ?)
            """,
            (sender["id"], value, recipient["username"]),
        )
        conn.execute(
            """
            INSERT INTO transactions (account_id, transaction_type, amount, counterparty_username)
            VALUES (?, 'TRANSFER_IN', ?, ?)
            """,
            (recipient["id"], value, sender["username"]),
        )

        conn.commit()
        new_balance = conn.execute(
            "SELECT balance FROM accounts WHERE id = ?",
            (sender["id"],),
        ).fetchone()["balance"]
        return float(new_balance)
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()


def get_transactions(
    account_id: int,
    limit: int = 20,
    db_path: str | Path = DEFAULT_DB_PATH,
) -> list[Transaction]:
    conn = get_connection(db_path)
    try:
        rows = conn.execute(
            """
            SELECT id, account_id, transaction_type, amount, counterparty_username, created_at
            FROM transactions
            WHERE account_id = ?
            ORDER BY id DESC
            LIMIT ?
            """,
            (account_id, limit),
        ).fetchall()
    finally:
        conn.close()

    result = []
    for r in rows:
        tx_type = r["transaction_type"]
        if r["counterparty_username"]:
            tx_type = f"{tx_type} ({r['counterparty_username']})"
        result.append(
            Transaction(
                id=r["id"],
                account_id=r["account_id"],
                transaction_type=tx_type,
                amount=float(r["amount"]),
                created_at=r["created_at"],
            )
        )
    return result
