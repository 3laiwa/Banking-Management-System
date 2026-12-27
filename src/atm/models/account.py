from dataclasses import dataclass
from datetime import datetime


@dataclass(frozen=True)
class Account:
    id: int
    username: str
    balance: float


@dataclass(frozen=True)
class Transaction:
    id: int
    account_id: int
    transaction_type: str
    amount: float
    created_at: datetime | str
