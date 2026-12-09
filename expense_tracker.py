"""
Smart Personal Expense & Budget Analyzer - Milestone 2 (Final)
Course: Computational Thinking and Programming (2026CSAE100), Bennett University
Team: Veer Pratap Singh, Priyank Pathak, Aashish Singh, Neeraj Tiwari, Pranav Kumar
"""
import calendar
import csv
import math
import os
from datetime import date, datetime

EXPENSE_FILE, BUDGET_FILE = "expenses.csv", "budget.csv"
EXPENSE_FIELDS = ["date", "type", "category", "amount", "description"]
BUDGET_FIELDS = ["category", "monthly_limit"]
EXPENSE_CATEGORIES = ("Food", "Travel", "Shopping", "Bills", "Education", "Entertainment", "Health", "Other")
INCOME_SOURCES = ("Allowance", "Part-time Job", "Freelance", "Gift", "Other Income")
SAVINGS_TARGET, SAFE_BELOW, CAUTION_BELOW = 30.0, 70.0, 90.0
LINE = "=" * 66


# ---------- MODULE 1: CSV storage ----------
def read_rows(path, fields, parse_row, what):
    """Read a CSV file; damaged rows are skipped with a warning."""
    if not os.path.exists(path):
        write_rows(path, fields, [])
    rows = []
    with open(path, newline="", encoding="utf-8") as f:
        reader = csv.DictReader(f)
        for row in reader:
            try:
                rows.append(parse_row(row))
            except (KeyError, TypeError, ValueError, AttributeError):
                print(f"  Warning: skipped damaged {what} row {reader.line_num}.")
    return rows


def write_rows(path, fields, rows, append=False):
    """Write rows with a header; append mode adds rows only if the file already has one."""
    needs_header = not append or not os.path.exists(path) or os.path.getsize(path) == 0
    with open(path, "a" if append else "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=fields)
        if needs_header:
            writer.writeheader()
        writer.writerows(rows)


def parse_transaction(row):
    record = {"date": row["date"].strip(), "type": row["type"].strip().lower(),
              "category": row["category"].strip(), "amount": float(row["amount"]),
              "description": (row["description"] or "").strip()}
    datetime.strptime(record["date"], "%Y-%m-%d")
    if record["type"] not in ("income", "expense") or not (0 < record["amount"] < math.inf):
        raise ValueError("bad record")
    return record


def parse_budget(row):
    category, limit = row["category"].strip(), float(row["monthly_limit"])
    if category not in EXPENSE_CATEGORIES or not (0 < limit < math.inf):
        raise ValueError("bad budget")
    return category, round(limit, 2)


def load_transactions(path=EXPENSE_FILE):
    return read_rows(path, EXPENSE_FIELDS, parse_transaction, "transaction")


def save_transaction(record, path=EXPENSE_FILE):
    write_rows(path, EXPENSE_FIELDS, [record], append=True)


def rewrite_transactions(records, path=EXPENSE_FILE):
    write_rows(path, EXPENSE_FIELDS, records)


def load_budgets(path=BUDGET_FILE):
    return dict(read_rows(path, BUDGET_FIELDS, parse_budget, "budget"))


def save_budgets(budgets, path=BUDGET_FILE):
    write_rows(path, BUDGET_FIELDS, [{"category": c, "monthly_limit": budgets[c]}
                                     for c in EXPENSE_CATEGORIES if c in budgets])


# ---------- MODULE 2: input validation & transactions ----------
def parse_number(text, allow_zero=False):
    try:
        value = float(text.strip())
    except ValueError:
        return None
    low_ok = value >= 0 if allow_zero else value > 0
    return round(value, 2) if low_ok and math.isfinite(value) else None


def parse_amount(text):
    return parse_number(text)


def parse_limit(text):
    return parse_number(text, allow_zero=True)


def parse_date(text):
    try:
        return datetime.strptime(text.strip().replace("/", "-"), "%Y-%m-%d").strftime("%Y-%m-%d")
    except ValueError:
        return None


def parse_month(text):
    try:
        return datetime.strptime(text.strip(), "%Y-%m").strftime("%Y-%m")
    except ValueError:
        return None


def ask(prompt, parser, error, default=None):
    """Keep asking until parser accepts the answer. An empty answer uses default if given."""
    while True:
        text = input(prompt).strip()
        if text == "" and default is not None:
            return default
        value = parser(text)
        if value is not None:
            return value
        print(f"  Error: {error}")


def ask_month(allow_all=False, label="Month YYYY-MM"):
    where = "all months" if allow_all else "current month"
    default = "" if allow_all else date.today().strftime("%Y-%m")
    return ask(f"{label} (Enter = {where}): ", parse_month,
               "invalid month. Use YYYY-MM (example: 2026-09).", default)


def ask_whole(prompt, low, high):
    return ask(prompt, lambda t: int(t) if t.isdigit() and low <= int(t) <= high else None,
               f"enter a whole number from {low} to {high}.")


def choose_category(kind):
    names = EXPENSE_CATEGORIES if kind == "expense" else INCOME_SOURCES
    print("Category:" if kind == "expense" else "Income source:")
    for number, name in enumerate(names, start=1):
        print(f"  {number}. {name}")

    def pick(text):
        if text.isdigit() and 1 <= int(text) <= len(names):
            return names[int(text) - 1]
        return next((n for n in names if n.lower() == text.lower()), None)
    return ask("Choose number or name: ", pick, f"choose a number from 1 to {len(names)} or type the name.")


def add_transaction(kind):
    print(f"\n--- Add {kind.capitalize()} ---")
    category = choose_category(kind)
    amount = ask("Amount (Rs.): ", parse_amount, "enter a number greater than zero (example: 250 or 99.50).")
    when = ask("Date YYYY-MM-DD (Enter = today): ", parse_date,
               "invalid date. Use YYYY-MM-DD (example: 2026-09-15).", date.today().strftime("%Y-%m-%d"))
    note = input("Short description (optional): ").strip()
    save_transaction({"date": when, "type": kind, "category": category, "amount": amount, "description": note})
    print(f"\n  {kind.capitalize()} of {money(amount)} added under {category}.")


def print_table(records):
    print("\n" + "-" * 80)
    print(f"{'No.':<5}{'Date':<12}{'Type':<9}{'Category':<15}{'Amount':>12}  Description\n" + "-" * 80)
    for n, t in enumerate(records, start=1):
        print(f"{n:<5}{t['date']:<12}{t['type']:<9}{t['category']:<15}{t['amount']:>12,.2f}  {t['description']}")
    print("-" * 80)


def show_transactions():
    month = ask_month(allow_all=True)
    data = sorted((t for t in load_transactions() if t["date"].startswith(month)), key=lambda t: t["date"])
    if data:
        print_table(data)
        print(f"{len(data)} record(s) shown.")
    else:
        print("\n  No transactions found.")


def delete_transaction():
    records = sorted(load_transactions(), key=lambda t: t["date"])
    if not records:
        print("\n  Nothing to delete yet.")
        return
    print_table(records)
    choice = ask_whole("Number to delete (0 to cancel): ", 0, len(records))
    if choice == 0:
        print("  Cancelled. Nothing deleted.")
        return
    removed = records.pop(choice - 1)
    rewrite_transactions(records)
    print(f"  Deleted: {removed['category']} {money(removed['amount'])} on {removed['date']}")


# ---------- MODULE 3: analysis ----------
def money(value):
    return f"Rs. {value:,.2f}"


def days_in_month(month):
    return calendar.monthrange(int(month[:4]), int(month[5:7]))[1]


def category_totals(records):
    totals = {}
    for t in records:
        if t["type"] == "expense":
            totals[t["category"]] = totals.get(t["category"], 0) + t["amount"]
    return totals


def summarise(transactions, month):
    records = [t for t in transactions if t["date"].startswith(month)]
    income = sum(t["amount"] for t in records if t["type"] == "income")
    expenses = sum(t["amount"] for t in records if t["type"] == "expense")
    savings = income - expenses
    ranking = sorted(category_totals(records).items(), key=lambda p: p[1], reverse=True)
    return {"month": month, "income": income, "expenses": expenses, "savings": savings,
            "rate": savings / income * 100 if income > 0 else 0.0,
            "avg_daily": expenses / days_in_month(month), "ranking": ranking, "count": len(records)}


def print_summary(s):
    print(f"\n{LINE}\n{'MONTHLY SUMMARY - ' + s['month']:^66}\n{LINE}")
    print(f"Total income            : {money(s['income'])}")
    print(f"Total expenses          : {money(s['expenses'])}")
    print(f"Net savings             : {money(s['savings'])}")
    print(f"Savings rate            : {s['rate']:.1f}%")
    print(f"Average daily spending  : {money(s['avg_daily'])}")
    if not s["ranking"]:
        print("\nNo expenses recorded this month.")
        return
    top, value = s["ranking"][0]
    print(f"Highest spending area   : {top} ({value / s['expenses'] * 100:.1f}% of expenses)")
    print("\nCategory ranking (highest to lowest):")
    print("-" * 66)
    for place, (name, value) in enumerate(s["ranking"], start=1):
        print(f"  {place}. {name:<15}{money(value):>16}{value / s['expenses'] * 100:>9.1f}%")


def compare_two_months():
    print("\n--- Compare Two Months ---")
    first, second = ask_month(label="First month"), ask_month(label="Second month")
    transactions = load_transactions()
    a, b = summarise(transactions, first), summarise(transactions, second)
    print(f"\n{LINE}\n{'':<22}{first:>20}{second:>20}\n" + "-" * 66)
    for label, x, y in [("Total income", a["income"], b["income"]),
                        ("Total expenses", a["expenses"], b["expenses"]),
                        ("Net savings", a["savings"], b["savings"])]:
        print(f"{label:<22}{money(x):>20}{money(y):>20}")
    print(f"{'Savings rate':<22}{a['rate']:>19.1f}%{b['rate']:>19.1f}%")
    print("-" * 66)
    print("Category spending (change = second month minus first month):")
    spent_a, spent_b = dict(a["ranking"]), dict(b["ranking"])
    for category in EXPENSE_CATEGORIES:
        x, y = spent_a.get(category, 0.0), spent_b.get(category, 0.0)
        if x or y:
            print(f"  {category:<15}{money(x):>16}{money(y):>16}   {'+' if y >= x else '-'}{money(abs(y - x))}")


# ---------- MODULE 4: budgets, health score & suggestions ----------
def budget_status(spent, limit):
    if not limit or limit <= 0:
        return None, "NO BUDGET"
    percent = spent / limit * 100
    if percent < SAFE_BELOW:
        return percent, "SAFE"
    if percent < CAUTION_BELOW:
        return percent, "CAUTION"
    return percent, ("WARNING" if percent <= 100 else "EXCEEDED")


def budget_rows(spent_by_category, budgets):
    rows = []
    for category in EXPENSE_CATEGORIES:
        if category in budgets:
            spent = spent_by_category.get(category, 0.0)
            percent, label = budget_status(spent, budgets[category])
            rows.append({"category": category, "spent": spent, "limit": budgets[category],
                         "percent": percent, "status": label, "within": percent <= 100})
    return rows


def health_score(savings_rate, rows):
    """Returns (total, savings marks, budget marks); each part is out of 50."""
    savings_marks = min(max(savings_rate, 0.0), SAVINGS_TARGET) / SAVINGS_TARGET * 50
    budget_marks = sum(r["within"] for r in rows) / len(rows) * 50 if rows else 0.0
    return round(savings_marks + budget_marks, 1), round(savings_marks, 1), round(budget_marks, 1)


def health_label(score):
    for limit, label in [(80, "Excellent"), (60, "Good"), (40, "Fair")]:
        if score >= limit:
            return label
    return "Needs attention"


def suggestions(s, rows):
    tips = []
    if s["income"] == 0:
        tips.append("No income recorded this month, so savings cannot be measured. Add your income.")
    elif s["rate"] < SAVINGS_TARGET:
        gap = SAVINGS_TARGET / 100 * s["income"] - s["savings"]
        tips.append(f"Savings rate is {s['rate']:.1f} %. Saving {money(gap)} more would reach the 30 % target.")
    for r in rows:
        if r["status"] == "EXCEEDED":
            tips.append(f"Cut {r['category']} spending: it is {money(r['spent'] - r['limit'])} over its budget.")
        elif r["status"] == "WARNING":
            tips.append(f"Slow down on {r['category']}: only {money(r['limit'] - r['spent'])} is left in its budget.")
    if not rows:
        tips.append("No category budgets are set. Set budgets so spending limits can be checked.")
    if s["ranking"] and s["ranking"][0][1] / s["expenses"] * 100 > 35:
        top, value = s["ranking"][0]
        tips.append(f"{top} takes {value / s['expenses'] * 100:.1f} % of expenses. Look for one cheaper option there.")
    return tips or ["Good work: the savings target is met and every budget is safe."]


def analyse_month(transactions, budgets, month):
    s = summarise(transactions, month)
    rows = budget_rows(dict(s["ranking"]), budgets)
    total, savings_marks, budget_marks = health_score(s["rate"], rows)
    return {"summary": s, "rows": rows, "score": total, "savings_marks": savings_marks,
            "budget_marks": budget_marks, "label": health_label(total), "tips": suggestions(s, rows)}


def set_budget():
    budgets = load_budgets()
    print("\n--- Set Category Budgets ---")
    for n, c in enumerate(EXPENSE_CATEGORIES, start=1):
        print(f"  {n}. {c:<15} current: {money(budgets[c]) if c in budgets else 'not set'}")
    number = ask_whole("Category number to change (0 to finish): ", 0, len(EXPENSE_CATEGORIES))
    if number == 0:
        print("  No changes made.")
        return
    category = EXPENSE_CATEGORIES[number - 1]
    value = ask(f"New monthly limit for {category} (Rs., 0 removes it): ", parse_limit,
                "enter a number of 0 or more (example: 2500).")
    if value == 0:
        budgets.pop(category, None)
        print(f"  Budget for {category} removed.")
    else:
        budgets[category] = value
        print(f"  Budget for {category} set to {money(value)}.")
    save_budgets(budgets)


def build_report(result):
    s = result["summary"]
    lines = [LINE, f"{'MONTHLY FINANCE REPORT - ' + s['month']:^66}", LINE,
             f"Total income           : {money(s['income'])}",
             f"Total expenses         : {money(s['expenses'])}",
             f"Net savings            : {money(s['savings'])}",
             f"Savings rate           : {s['rate']:.1f}%",
             f"Average daily spending : {money(s['avg_daily'])}", "", "BUDGET STATUS", "-" * 66]
    if result["rows"]:
        lines.append(f"{'Category':<15}{'Spent':>14}{'Budget':>14}{'Used':>10}  Status")
        lines += [f"{r['category']:<15}{money(r['spent']):>14}{money(r['limit']):>14}"
                  f"{r['percent']:>9.1f}%  {r['status']}" for r in result["rows"]]
    else:
        lines.append("No category budgets set.")
    lines += ["", "HEALTH SCORE", "-" * 66,
              f"Score: {result['score']:.1f} / 100 ({result['label']})",
              f"Savings marks: {result['savings_marks']:.1f} / 50     Budget marks: {result['budget_marks']:.1f} / 50",
              "", "SUGGESTIONS", "-" * 66]
    lines += [f"{i}. {tip}" for i, tip in enumerate(result["tips"], start=1)]
    return "\n".join(lines) + "\n"


def save_monthly_report():
    month = ask_month()
    result = analyse_month(load_transactions(), load_budgets(), month)
    if result["summary"]["count"] == 0:
        print(f"\n  No transactions found for {month}. No report written.")
        return
    text, filename = build_report(result), f"report_{month}.txt"
    with open(filename, "w", encoding="utf-8") as f:
        f.write(text)
    print("\n" + text + "\n" + f"  Report saved as {filename}")


# ---------- MODULE 5: chart, menu & integration ----------
def show_chart():
    month = ask_month()
    s = summarise(load_transactions(), month)
    if not s["ranking"]:
        print(f"\n  No expenses for {month}, so there is nothing to chart.")
        return
    try:
        import matplotlib
        matplotlib.use("Agg")
        import matplotlib.pyplot as plt
    except ImportError:
        print("  Matplotlib is not installed (pip install matplotlib). Text chart shown instead.")
        for name, value in s["ranking"]:
            print(f"  {name:<15}{'#' * max(1, round(value / s['expenses'] * 40))} {money(value)}")
        return
    names, values = zip(*s["ranking"][::-1])
    fig, ax = plt.subplots(figsize=(8, 5))
    ax.barh(names, values, color="#4C78A8")
    for i, value in enumerate(values):
        ax.text(value, i, f" Rs. {value:,.0f}", va="center")
    ax.set_xlabel("Amount (Rs.)")
    ax.set_title(f"Spending by category - {month}")
    fig.tight_layout()
    fig.savefig(f"spending_chart_{month}.png", dpi=120)
    plt.close(fig)
    print(f"  Chart saved as spending_chart_{month}.png")


MENU = [" 1. Add Income", " 2. Add Expense", " 3. View Transactions", " 4. Delete a Transaction",
        " 5. Monthly Summary", " 6. Set Category Budgets", " 7. Budget Status & Health Score",
        " 8. Compare Two Months", " 9. Save Monthly Report (TXT)", "10. Spending Chart (PNG)", " 0. Exit"]


def main():
    read_rows(EXPENSE_FILE, EXPENSE_FIELDS, parse_transaction, "transaction")
    read_rows(BUDGET_FILE, BUDGET_FIELDS, parse_budget, "budget")
    actions = {
        "1": lambda: add_transaction("income"),
        "2": lambda: add_transaction("expense"),
        "3": show_transactions,
        "4": delete_transaction,
        "5": lambda: print_summary(summarise(load_transactions(), ask_month())),
        "6": set_budget,
        "7": lambda: print("\n" + build_report(analyse_month(load_transactions(), load_budgets(), ask_month()))),
        "8": compare_two_months,
        "9": save_monthly_report,
        "10": show_chart,
    }
    while True:
        print(f"\n{LINE}\n{'SMART PERSONAL EXPENSE & BUDGET ANALYZER':^66}\n{'Milestone 2 - Final':^66}\n{LINE}")
        print("\n".join(MENU) + "\n" + "-" * 66)
        try:
            choice = input("Enter your choice (0-10): ").strip()
            if choice == "0":
                print("\nThank you for using the Expense Analyzer. Goodbye!")
                break
            if choice in actions:
                actions[choice]()
            else:
                print("\n  Invalid choice. Please enter a number from 0 to 10.")
        except (EOFError, KeyboardInterrupt):
            print("\n\nProgram closed safely. Your data is saved.")
            break


if __name__ == "__main__":
    main()
