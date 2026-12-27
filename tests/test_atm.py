import pytest

from atm.database.database import initialize_database
from atm.services.atm import (
    InsufficientFundsError,
    InvalidInputError,
    UserExistsError,
    create_account,
    deposit,
    get_balance,
    get_transactions,
    login,
    transfer,
    withdraw,
)


@pytest.fixture()
def db_path(tmp_path):
    path = tmp_path / "test_atm.db"
    initialize_database(path)
    return path


def test_create_login_and_duplicate(db_path):
    acc_id = create_account("alice", "secret123", db_path=db_path)
    assert acc_id > 0
    assert login("alice", "secret123", db_path=db_path) == acc_id
    assert login("alice", "wrong", db_path=db_path) is None

    with pytest.raises(UserExistsError):
        create_account("alice", "secret123", db_path=db_path)


def test_deposit_withdraw_and_history(db_path):
    acc_id = create_account("bob", "secret123", db_path=db_path)
    assert deposit(acc_id, 200.0, db_path=db_path) == 200.0
    assert withdraw(acc_id, 75.5, db_path=db_path) == 124.5
    assert get_balance(acc_id, db_path=db_path) == 124.5

    txs = get_transactions(acc_id, db_path=db_path)
    assert len(txs) == 2
    assert txs[0].transaction_type == "WITHDRAWAL"
    assert txs[1].transaction_type == "DEPOSIT"


def test_insufficient_funds_and_validation(db_path):
    acc_id = create_account("carol", "secret123", db_path=db_path)
    with pytest.raises(InsufficientFundsError):
        withdraw(acc_id, 50.0, db_path=db_path)

    with pytest.raises(InvalidInputError):
        deposit(acc_id, -10.0, db_path=db_path)


def test_transfer_between_accounts(db_path):
    alice_id = create_account("alice", "secret123", db_path=db_path)
    bob_id = create_account("bob", "secret123", db_path=db_path)
    deposit(alice_id, 300.0, db_path=db_path)

    new_alice_bal = transfer(alice_id, "bob", 120.0, db_path=db_path)
    assert new_alice_bal == 180.0
    assert get_balance(bob_id, db_path=db_path) == 120.0

    with pytest.raises(InvalidInputError):
        transfer(alice_id, "alice", 10.0, db_path=db_path)
