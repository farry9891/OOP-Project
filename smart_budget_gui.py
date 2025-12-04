import os
import tkinter as tk
from tkinter import messagebox, simpledialog

from smart_budget import FinanceApp, Date, SavingsGoal


# Create the main app object (backend with OOP + file handling)
app = FinanceApp()


# ---------- GUI HELPER FUNCTIONS ----------

def show_accounts():
    accounts = app.account_manager.list_accounts()
    if not accounts:
        messagebox.showinfo("Accounts", "No accounts yet.")
        return
    text = "ID | Type | Name | Balance\n"
    text += "-" * 40 + "\n"
    for acc in accounts:
        text += f"{acc.id} | {acc.account_type()} | {acc.name} | {acc.balance:.2f}\n"
    messagebox.showinfo("Accounts", text)


def add_cash_wallet():
    name = simpledialog.askstring("Cash Wallet", "Enter wallet name:")
    if not name:
        return
    bal_str = simpledialog.askstring("Cash Wallet", "Enter opening balance (number):", initialvalue="0")
    if bal_str is None:
        return
    try:
        bal = float(bal_str or "0")
    except ValueError:
        messagebox.showerror("Error", "Invalid balance.")
        return
    app.account_manager.create_cash_wallet(name, bal)
    app.save_data()
    messagebox.showinfo("Cash Wallet", "Cash wallet added.")


def add_bank_account():
    name = simpledialog.askstring("Bank Account", "Enter account name:")
    if not name:
        return
    bank_name = simpledialog.askstring("Bank Account", "Enter bank name:")
    if bank_name is None:
        return
    bal_str = simpledialog.askstring("Bank Account", "Enter opening balance (number):", initialvalue="0")
    if bal_str is None:
        return
    try:
        bal = float(bal_str or "0")
    except ValueError:
        messagebox.showerror("Error", "Invalid balance.")
        return
    app.account_manager.create_bank_account(name, bank_name, bal)
    app.save_data()
    messagebox.showinfo("Bank Account", "Bank account added.")


def add_digital_wallet():
    name = simpledialog.askstring("Digital Wallet", "Enter wallet name:")
    if not name:
        return
    provider = simpledialog.askstring("Digital Wallet", "Enter provider (e.g. GPay, Paytm):")
    if provider is None:
        return
    bal_str = simpledialog.askstring("Digital Wallet", "Enter opening balance (number):", initialvalue="0")
    if bal_str is None:
        return
    try:
        bal = float(bal_str or "0")
    except ValueError:
        messagebox.showerror("Error", "Invalid balance.")
        return
    app.account_manager.create_digital_wallet(name, provider, bal)
    app.save_data()
    messagebox.showinfo("Digital Wallet", "Digital wallet added.")


def parse_date_from_user(title="Date"):
    date_str = simpledialog.askstring(title, "Enter date (dd-mm-yyyy):", initialvalue="03-12-2025")
    if date_str is None:
        return None
    try:
        return Date.from_string(date_str)
    except Exception:
        messagebox.showerror("Error", "Invalid date format.")
        return None


def add_income():
    if not app.account_manager.list_accounts():
        messagebox.showinfo("Add Income", "No accounts found. Please add an account first.")
        return

    show_accounts()
    acc_id_str = simpledialog.askstring("Add Income", "Enter account ID:")
    if acc_id_str is None:
        return
    try:
        acc_id = int(acc_id_str)
    except ValueError:
        messagebox.showerror("Error", "Invalid account ID.")
        return
    acc = app.account_manager.find_by_id(acc_id)
    if acc is None:
        messagebox.showerror("Error", "Account not found.")
        return

    date = parse_date_from_user("Income Date")
    if date is None:
        return

    amount_str = simpledialog.askstring("Add Income", "Enter amount:")
    if amount_str is None:
        return
    try:
        amount = float(amount_str)
    except ValueError:
        messagebox.showerror("Error", "Invalid amount.")
        return

    note = simpledialog.askstring("Add Income", "Enter note/description:", initialvalue="Salary") or ""
    source = simpledialog.askstring("Add Income", "Enter source (e.g. parents, freelance):", initialvalue="Parents") or ""

    tx = app.transaction_manager.add_income(date, amount, acc_id, note, source)
    acc.deposit(amount)

    if app.savings_goal is not None:
        use_for_saving = messagebox.askyesno("Savings Goal", "Add some of this income to savings goal?")
        if use_for_saving:
            save_str = simpledialog.askstring("Savings Goal", "How much to save from this income?", initialvalue=str(amount))
            if save_str is not None:
                try:
                    save_amt = float(save_str)
                    if 0 < save_amt <= amount:
                        app.savings_goal.add_saving(save_amt)
                except ValueError:
                    messagebox.showerror("Error", "Invalid savings amount.")

    app.save_data()
    messagebox.showinfo("Add Income", f"Income added with ID {tx.id}.")


def add_expense():
    if not app.account_manager.list_accounts():
        messagebox.showinfo("Add Expense", "No accounts found. Please add an account first.")
        return

    show_accounts()
    acc_id_str = simpledialog.askstring("Add Expense", "Enter account ID:")
    if acc_id_str is None:
        return
    try:
        acc_id = int(acc_id_str)
    except ValueError:
        messagebox.showerror("Error", "Invalid account ID.")
        return
    acc = app.account_manager.find_by_id(acc_id)
    if acc is None:
        messagebox.showerror("Error", "Account not found.")
        return

    date = parse_date_from_user("Expense Date")
    if date is None:
        return

    amount_str = simpledialog.askstring("Add Expense", "Enter amount:")
    if amount_str is None:
        return
    try:
        amount = float(amount_str)
    except ValueError:
        messagebox.showerror("Error", "Invalid amount.")
        return

    note = simpledialog.askstring("Add Expense", "Enter note/description:", initialvalue="Food") or ""
    category = simpledialog.askstring("Add Expense", "Enter category (e.g. Food, Rent, Travel):", initialvalue="Food") or "Other"

    tx = app.transaction_manager.add_expense(date, amount, acc_id, note, category)

    if not acc.withdraw(amount):
        messagebox.showwarning("Warning", "Not enough balance. Expense recorded but not deducted from account.")
    else:
        messagebox.showinfo("Account", "Expense deducted from account balance.")

    month = date.month
    year = date.year
    budget = app.budget_manager.add_expense_to_budget(category, month, year, amount)
    if budget:
        if budget.is_exceeded():
            messagebox.showwarning("Budget", f"Budget exceeded for {category} in {month}-{year}!")
        else:
            messagebox.showinfo(
                "Budget",
                f"Updated budget for {category}.\nSpent {budget.spent.amount:.2f}/{budget.limit.amount:.2f}",
            )

    app.save_data()
    messagebox.showinfo("Add Expense", f"Expense added with ID {tx.id}.")


def show_summary():
    total_income = app.transaction_manager.total_income()
    total_expense = app.transaction_manager.total_expense()
    net = total_income - total_expense

    text = ""
    text += f"Total Income : {total_income:.2f}\n"
    text += f"Total Expense: {total_expense:.2f}\n"
    text += f"Net Savings  : {net:.2f}\n\n"

    txs = app.transaction_manager.list_transactions()[-5:]
    if not txs:
        text += "No transactions yet."
    else:
        text += "Recent Transactions:\n"
        for t in txs:
            text += f"[{t.id}] {t.date.to_string()} | {t.tx_type()} | {t.amount:.2f} | {t.note}\n"

    messagebox.showinfo("Summary", text)


def set_budget():
    category = simpledialog.askstring("Set Budget", "Enter category name (e.g. Food):", initialvalue="Food")
    if not category:
        return
    month_str = simpledialog.askstring("Set Budget", "Enter month (1-12):", initialvalue="12")
    if month_str is None:
        return
    year_str = simpledialog.askstring("Set Budget", "Enter year:", initialvalue="2025")
    if year_str is None:
        return
    limit_str = simpledialog.askstring("Set Budget", "Enter limit amount:", initialvalue="500")
    if limit_str is None:
        return
    try:
        month = int(month_str)
        year = int(year_str)
        limit = float(limit_str)
    except ValueError:
        messagebox.showerror("Error", "Invalid month/year/limit.")
        return

    app.budget_manager.set_budget(category, month, year, limit)
    app.save_data()
    messagebox.showinfo("Budget", "Budget set/updated.")


def view_budgets():
    if not app.budget_manager.budgets:
        messagebox.showinfo("Budgets", "No budgets found.")
        return
    text = "Category | Month-Year | Limit | Spent | Status\n"
    text += "-" * 55 + "\n"
    for b in app.budget_manager.budgets:
        status = "EXCEEDED" if b.is_exceeded() else "OK"
        text += (
            f"{b.category:8s} | {b.month:02d}-{b.year} | "
            f"{b.limit.amount:.2f} | {b.spent.amount:.2f} | {status}\n"
        )
    messagebox.showinfo("Budgets", text)


def manage_savings_goal():
    if app.savings_goal is None:
        create = messagebox.askyesno("Savings Goal", "No savings goal set. Create one?")
        if not create:
            return
        name = simpledialog.askstring("Savings Goal", "Goal name (e.g. New Laptop):", initialvalue="New Laptop")
        if not name:
            return
        target_str = simpledialog.askstring("Savings Goal", "Target amount:", initialvalue="50000")
        if target_str is None:
            return
        try:
            target = float(target_str)
        except ValueError:
            messagebox.showerror("Error", "Invalid target.")
            return
        app.savings_goal = SavingsGoal(name, target)
        app.save_data()
        messagebox.showinfo("Savings Goal", "Savings goal created.")
    else:
        sg = app.savings_goal
        text = ""
        text += f"Name   : {sg.name}\n"
        text += f"Target : {sg.target.amount:.2f}\n"
        text += f"Current: {sg.current.amount:.2f}\n"
        text += f"Status : {'ACHIEVED' if sg.is_achieved() else 'IN PROGRESS'}\n"
        messagebox.showinfo("Savings Goal", text)
        add = messagebox.askyesno("Savings Goal", "Add manual saving amount?")
        if add:
            amt_str = simpledialog.askstring("Savings Goal", "Amount to add:", initialvalue="1000")
            if amt_str is not None:
                try:
                    amt = float(amt_str)
                    sg.add_saving(amt)
                    app.save_data()
                    messagebox.showinfo("Savings Goal", "Savings updated.")
                except ValueError:
                    messagebox.showerror("Error", "Invalid amount.")


def reset_data():
    if not messagebox.askyesno("Reset All Data", "Are you sure? This will delete all saved data."):
        return

    if os.path.exists("smartbudget_data.json"):
        os.remove("smartbudget_data.json")

    app.account_manager.accounts.clear()
    app.transaction_manager.transactions.clear()
    app.budget_manager.budgets.clear()
    app.savings_goal = None

    app.account_manager._next_id = 1
    app.transaction_manager._next_id = 1

    app.save_data()
    messagebox.showinfo("Reset Data", "All data has been wiped. The application is now fresh.")


def on_close():
    app.save_data()
    root.destroy()


# ---------- BUILD MAIN WINDOW ----------

root = tk.Tk()
root.title("SmartBudget – Student Finance Manager")

main_frame = tk.Frame(root, padx=20, pady=20)
main_frame.pack()

tk.Label(main_frame, text="SmartBudget – Student Finance Manager", font=("Arial", 14, "bold")).pack(pady=10)

tk.Button(main_frame, text="Show Accounts", width=30, command=show_accounts).pack(pady=3)
tk.Button(main_frame, text="Add Cash Wallet", width=30, command=add_cash_wallet).pack(pady=3)
tk.Button(main_frame, text="Add Bank Account", width=30, command=add_bank_account).pack(pady=3)
tk.Button(main_frame, text="Add Digital Wallet", width=30, command=add_digital_wallet).pack(pady=3)
tk.Button(main_frame, text="Add Income", width=30, command=add_income).pack(pady=3)
tk.Button(main_frame, text="Add Expense", width=30, command=add_expense).pack(pady=3)
tk.Button(main_frame, text="View Summary", width=30, command=show_summary).pack(pady=3)
tk.Button(main_frame, text="Set Budget", width=30, command=set_budget).pack(pady=3)
tk.Button(main_frame, text="View Budgets", width=30, command=view_budgets).pack(pady=3)
tk.Button(main_frame, text="Savings Goal", width=30, command=manage_savings_goal).pack(pady=3)
tk.Button(main_frame, text="Reset All Data", width=30, fg="red", command=reset_data).pack(pady=3)
tk.Button(main_frame, text="Exit", width=30, command=on_close).pack(pady=10)

root.protocol("WM_DELETE_WINDOW", on_close)

root.mainloop()

