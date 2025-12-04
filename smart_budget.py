from abc import ABC, abstractmethod
import json
from typing import List, Optional


# ---------- BASIC UTILITY CLASSES ----------

class Date:
    def __init__(self, day: int, month: int, year: int):
        self.day = day
        self.month = month
        self.year = year

    def to_string(self) -> str:
        return f"{self.day:02d}-{self.month:02d}-{self.year}"

    @staticmethod
    def from_string(s: str) -> "Date":
        try:
            d, m, y = map(int, s.split("-"))
            return Date(d, m, y)
        except Exception:
            # fallback if something goes wrong
            return Date(1, 1, 2000)


class Money:
    def __init__(self, amount: float):
        self._amount = float(amount)

    @property
    def amount(self) -> float:
        return self._amount

    def add(self, value: float):
        self._amount += value

    def subtract(self, value: float):
        self._amount -= value

    def to_float(self) -> float:
        return self._amount


class User:
    def __init__(self, name: str):
        self._name = name

    @property
    def name(self) -> str:
        return self._name


# ---------- ACCOUNT HIERARCHY (ABSTRACTION + INHERITANCE) ----------

class Account(ABC):
    def __init__(self, account_id: int, name: str, balance: float = 0.0):
        self._id = account_id
        self._name = name
        self._balance = Money(balance)

    @property
    def id(self) -> int:
        return self._id

    @property
    def name(self) -> str:
        return self._name

    @property
    def balance(self) -> float:
        return self._balance.amount

    def deposit(self, amount: float):
        self._balance.add(amount)

    def withdraw(self, amount: float) -> bool:
        if amount <= self._balance.amount:
            self._balance.subtract(amount)
            return True
        return False

    @abstractmethod
    def account_type(self) -> str:
        pass

    def to_dict(self) -> dict:
        return {
            "id": self._id,
            "name": self._name,
            "balance": self._balance.amount,
            "type": self.account_type(),
        }


class BankAccount(Account):
    def __init__(self, account_id: int, name: str, bank_name: str, balance: float = 0.0):
        super().__init__(account_id, name, balance)
        self.bank_name = bank_name

    def account_type(self) -> str:
        return "BANK"

    def to_dict(self) -> dict:
        data = super().to_dict()
        data["bank_name"] = self.bank_name
        return data


class CashWallet(Account):
    def account_type(self) -> str:
        return "CASH"


class DigitalWallet(Account):
    def __init__(self, account_id: int, name: str, provider_name: str, balance: float = 0.0):
        super().__init__(account_id, name, balance)
        self.provider_name = provider_name

    def account_type(self) -> str:
        return "DIGITAL"

    def to_dict(self) -> dict:
        data = super().to_dict()
        data["provider_name"] = self.provider_name
        return data


# ---------- TRANSACTION HIERARCHY (POLYMORPHISM) ----------

class Transaction(ABC):
    def __init__(self, tx_id: int, date: Date, amount: float, account_id: int, note: str):
        self._id = tx_id
        self._date = date
        self._amount = Money(amount)
        self._account_id = account_id
        self._note = note

    @property
    def id(self) -> int:
        return self._id

    @property
    def date(self) -> Date:
        return self._date

    @property
    def amount(self) -> float:
        return self._amount.amount

    @property
    def account_id(self) -> int:
        return self._account_id

    @property
    def note(self) -> str:
        return self._note

    @abstractmethod
    def tx_type(self) -> str:
        pass

    def base_dict(self) -> dict:
        return {
            "id": self._id,
            "date": self._date.to_string(),
            "amount": self._amount.amount,
            "account_id": self._account_id,
            "note": self._note,
            "type": self.tx_type(),
        }


class IncomeTransaction(Transaction):
    def __init__(self, tx_id: int, date: Date, amount: float, account_id: int, note: str, source: str):
        super().__init__(tx_id, date, amount, account_id, note)
        self.source = source

    def tx_type(self) -> str:
        return "INCOME"

    def to_dict(self) -> dict:
        data = self.base_dict()
        data["source"] = self.source
        return data


class ExpenseTransaction(Transaction):
    def __init__(self, tx_id: int, date: Date, amount: float, account_id: int, note: str, category: str):
        super().__init__(tx_id, date, amount, account_id, note)
        self.category = category

    @property
    def category_name(self) -> str:
        return self.category

    def tx_type(self) -> str:
        return "EXPENSE"

    def to_dict(self) -> dict:
        data = self.base_dict()
        data["category"] = self.category
        return data


# ---------- CATEGORY, BUDGET, SAVINGS GOAL ----------

class Category:
    def __init__(self, name: str):
        self.name = name


class Budget:
    def __init__(self, category: str, month: int, year: int, limit_amount: float):
        self.category = category
        self.month = month
        self.year = year
        self.limit = Money(limit_amount)
        self.spent = Money(0.0)

    def add_expense(self, amount: float):
        self.spent.add(amount)

    def is_exceeded(self) -> bool:
        return self.spent.amount > self.limit.amount

    def to_dict(self) -> dict:
        return {
            "category": self.category,
            "month": self.month,
            "year": self.year,
            "limit": self.limit.amount,
            "spent": self.spent.amount,
        }

    @staticmethod
    def from_dict(data: dict) -> "Budget":
        b = Budget(data["category"], data["month"], data["year"], data["limit"])
        b.spent = Money(data.get("spent", 0.0))
        return b


class SavingsGoal:
    def __init__(self, name: str, target: float):
        self.name = name
        self.target = Money(target)
        self.current = Money(0.0)

    def add_saving(self, amount: float):
        self.current.add(amount)

    def is_achieved(self) -> bool:
        return self.current.amount >= self.target.amount

    def to_dict(self) -> dict:
        return {
            "name": self.name,
            "target": self.target.amount,
            "current": self.current.amount,
        }

    @staticmethod
    def from_dict(data: dict) -> "SavingsGoal":
        sg = SavingsGoal(data["name"], data["target"])
        sg.current = Money(data.get("current", 0.0))
        return sg


# ---------- MANAGERS (MODULARIZATION) ----------

class AccountManager:
    def __init__(self):
        self.accounts: List[Account] = []
        self._next_id = 1

    def add_account(self, account: Account):
        self.accounts.append(account)
        self._next_id = max(self._next_id, account.id + 1)

    def create_bank_account(self, name: str, bank_name: str, balance: float = 0.0):
        acc = BankAccount(self._next_id, name, bank_name, balance)
        self.add_account(acc)

    def create_cash_wallet(self, name: str, balance: float = 0.0):
        acc = CashWallet(self._next_id, name, balance)
        self.add_account(acc)

    def create_digital_wallet(self, name: str, provider: str, balance: float = 0.0):
        acc = DigitalWallet(self._next_id, name, provider, balance)
        self.add_account(acc)

    def list_accounts(self) -> List[Account]:
        return self.accounts

    def find_by_id(self, acc_id: int) -> Optional[Account]:
        for acc in self.accounts:
            if acc.id == acc_id:
                return acc
        return None

    def to_list(self) -> List[dict]:
        result = []
        for acc in self.accounts:
            result.append(acc.to_dict())
        return result

    def load_from_list(self, data_list: List[dict]):
        self.accounts.clear()
        max_id = 0
        for data in data_list:
            acc_type = data.get("type")
            if acc_type == "BANK":
                acc = BankAccount(data["id"], data["name"], data.get("bank_name", ""), data["balance"])
            elif acc_type == "DIGITAL":
                acc = DigitalWallet(data["id"], data["name"], data.get("provider_name", ""), data["balance"])
            else:
                acc = CashWallet(data["id"], data["name"], data["balance"])
            self.accounts.append(acc)
            if acc.id > max_id:
                max_id = acc.id
        self._next_id = max_id + 1


class TransactionManager:
    def __init__(self):
        self.transactions: List[Transaction] = []
        self._next_id = 1

    def add_income(self, date: Date, amount: float, account_id: int, note: str, source: str) -> IncomeTransaction:
        tx = IncomeTransaction(self._next_id, date, amount, account_id, note, source)
        self.transactions.append(tx)
        self._next_id += 1
        return tx

    def add_expense(self, date: Date, amount: float, account_id: int, note: str, category: str) -> ExpenseTransaction:
        tx = ExpenseTransaction(self._next_id, date, amount, account_id, note, category)
        self.transactions.append(tx)
        self._next_id += 1
        return tx

    def list_transactions(self) -> List[Transaction]:
        return self.transactions

    def total_income(self) -> float:
        return sum(t.amount for t in self.transactions if isinstance(t, IncomeTransaction))

    def total_expense(self) -> float:
        return sum(t.amount for t in self.transactions if isinstance(t, ExpenseTransaction))

    def to_list(self) -> List[dict]:
        result = []
        for t in self.transactions:
            result.append(t.to_dict())
        return result

    def load_from_list(self, data_list: List[dict]):
        self.transactions.clear()
        max_id = 0
        for d in data_list:
            date = Date.from_string(d["date"])
            if d["type"] == "INCOME":
                tx = IncomeTransaction(d["id"], date, d["amount"], d["account_id"], d["note"], d.get("source", ""))
            else:
                tx = ExpenseTransaction(d["id"], date, d["amount"], d["account_id"], d["note"], d.get("category", "Other"))
            self.transactions.append(tx)
            if tx.id > max_id:
                max_id = tx.id
        self._next_id = max_id + 1


class BudgetManager:
    def __init__(self):
        self.budgets: List[Budget] = []

    def find_budget(self, category: str, month: int, year: int) -> Optional[Budget]:
        for b in self.budgets:
            if b.category == category and b.month == month and b.year == year:
                return b
        return None

    def set_budget(self, category: str, month: int, year: int, limit_amount: float):
        b = self.find_budget(category, month, year)
        if b is None:
            b = Budget(category, month, year, limit_amount)
            self.budgets.append(b)
        else:
            b.limit = Money(limit_amount)

    def add_expense_to_budget(self, category: str, month: int, year: int, amount: float):
        b = self.find_budget(category, month, year)
        if b:
            b.add_expense(amount)
            return b
        return None

    def to_list(self) -> List[dict]:
        return [b.to_dict() for b in self.budgets]

    def load_from_list(self, data_list: List[dict]):
        self.budgets = [Budget.from_dict(d) for d in data_list]


class StorageManager:
    def __init__(self, filename: str = "smartbudget_data.json"):
        self.filename = filename

    def save_all(
        self,
        account_manager: AccountManager,
        transaction_manager: TransactionManager,
        budget_manager: BudgetManager,
        savings_goal: Optional[SavingsGoal],
    ):
        data = {
            "accounts": account_manager.to_list(),
            "transactions": transaction_manager.to_list(),
            "budgets": budget_manager.to_list(),
            "savings_goal": savings_goal.to_dict() if savings_goal else None,
        }
        with open(self.filename, "w") as f:
            json.dump(data, f, indent=2)

    def load_all(
        self,
        account_manager: AccountManager,
        transaction_manager: TransactionManager,
        budget_manager: BudgetManager,
    ) -> Optional[SavingsGoal]:
        try:
            with open(self.filename, "r") as f:
                data = json.load(f)
        except FileNotFoundError:
            return None

        account_manager.load_from_list(data.get("accounts", []))
        transaction_manager.load_from_list(data.get("transactions", []))
        budget_manager.load_from_list(data.get("budgets", []))
        sg_data = data.get("savings_goal")
        if sg_data:
            return SavingsGoal.from_dict(sg_data)
        return None


# ---------- MAIN APP (UI + FLOW FOR BACKEND) ----------

class FinanceApp:
    def __init__(self):
        self.user = User("Student")
        self.account_manager = AccountManager()
        self.transaction_manager = TransactionManager()
        self.budget_manager = BudgetManager()
        self.storage = StorageManager()
        self.savings_goal: Optional[SavingsGoal] = None
        self.load_data()

    def load_data(self):
        sg = self.storage.load_all(self.account_manager, self.transaction_manager, self.budget_manager)
        if sg:
            self.savings_goal = sg

    def save_data(self):
        self.storage.save_all(self.account_manager, self.transaction_manager, self.budget_manager, self.savings_goal)


# ---------- OPTIONAL TERMINAL UI (NOT USED WITH GUI) ----------

def main():
    # This main can be left empty or used for terminal testing if you want.
    print("Run smart_budget_gui.py for the GUI version of SmartBudget.")


if __name__ == "__main__":
    main()

