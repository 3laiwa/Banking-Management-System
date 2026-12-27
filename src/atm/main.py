from atm.database.database import initialize_database
from atm.services.atm import (
    ATMError,
    create_account,
    deposit,
    get_account,
    get_transactions,
    login,
    transfer,
    withdraw,
)


def _prompt_amount(label: str = "Amount: ") -> float | None:
    raw = input(label).strip()
    try:
        return float(raw)
    except ValueError:
        print("Invalid amount. Please enter a numeric value.")
        return None


def main() -> None:
    initialize_database()

    while True:
        print("\n===== ATM BANKING SYSTEM =====")
        print("1. Create Account")
        print("2. Login")
        print("3. Exit")

        choice = input("Choose: ").strip()

        if choice == "1":
            username = input("Username: ")
            password = input("Password: ")
            try:
                account_id = create_account(username, password)
                print(f"Account created successfully! (ID: {account_id})")
            except ATMError as exc:
                print(f"Account creation failed: {exc}")

        elif choice == "2":
            username = input("Username: ")
            password = input("Password: ")
            account_id = login(username, password)

            if account_id is None:
                print("Invalid username or password.")
                continue

            print("Login successful!")
            while True:
                account = get_account(account_id)
                if account is None:
                    print("Session error: account not found.")
                    break

                print(f"\n--- Welcome, {account.username} | Balance: {account.balance:.2f} ---")
                print("1. Balance")
                print("2. Deposit")
                print("3. Withdraw")
                print("4. Transfer")
                print("5. Transaction History")
                print("6. Logout")

                action = input("Choose: ").strip()

                if action == "1":
                    print(f"Current Balance: {account.balance:.2f}")

                elif action == "2":
                    amount = _prompt_amount()
                    if amount is None:
                        continue
                    try:
                        new_bal = deposit(account_id, amount)
                        print(f"Deposit successful! New balance: {new_bal:.2f}")
                    except ATMError as exc:
                        print(f"Deposit failed: {exc}")

                elif action == "3":
                    amount = _prompt_amount()
                    if amount is None:
                        continue
                    try:
                        new_bal = withdraw(account_id, amount)
                        print(f"Withdrawal successful! New balance: {new_bal:.2f}")
                    except ATMError as exc:
                        print(f"Withdrawal failed: {exc}")

                elif action == "4":
                    recipient = input("Recipient username: ")
                    amount = _prompt_amount()
                    if amount is None:
                        continue
                    try:
                        new_bal = transfer(account_id, recipient, amount)
                        print(f"Transfer successful! New balance: {new_bal:.2f}")
                    except ATMError as exc:
                        print(f"Transfer failed: {exc}")

                elif action == "5":
                    txs = get_transactions(account_id)
                    if not txs:
                        print("No transactions yet.")
                    else:
                        print("\nID | Type | Amount | Timestamp")
                        for tx in txs:
                            print(f"{tx.id} | {tx.transaction_type} | {tx.amount:.2f} | {tx.created_at}")

                elif action == "6":
                    break
                else:
                    print("Invalid choice.")

        elif choice == "3":
            print("Goodbye.")
            break
        else:
            print("Invalid choice.")


if __name__ == "__main__":
    main()
