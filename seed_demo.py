"""Fill an empty mealmate.db with the November 2026 demo data shown in the report.

    python3 seed_demo.py

Everything goes through the normal services, so the usual validation applies.
"""
from datetime import date

from app import create_app
from app.db import Database
from app.expenses.service import ExpenseService
from app.meals.service import MealService
from app.members.service import MemberService
from app.payments.service import PaymentService

JOINED_ON = "2026-11-29"

# name, room, phone, meals in November, meals on 28 Nov
MEMBERS = [
    ("Mahi Hasan", "214", "01712345678", 52, 2),
    ("Tanvir Ahmed", "214", "01812345671", 53, 2),
    ("Rakib Islam", "215", "01912345672", 52, 1),
    ("Sabbir Rahman", "215", "01612345673", 53, 3),
    ("Arif Hossain", "216", "01312345675", 58, 3),
    ("Nayeem Khan", "216", "01512345674", 46, 2),
]

EXPENSES = [
    ("2026-11-01", "Soybean oil 5 L", 1030), ("2026-11-03", "Fish (rui) 4 kg", 1770),
    ("2026-11-05", "Onion & spices", 1360), ("2026-11-07", "Rice 25 kg", 520),
    ("2026-11-09", "Vegetables", 1650), ("2026-11-11", "Vegetables", 940),
    ("2026-11-13", "Gas cylinder", 1330), ("2026-11-15", "Onion & spices", 1340),
    ("2026-11-17", "Eggs 60 pcs", 650), ("2026-11-19", "Fish (rui) 4 kg", 710),
    ("2026-11-21", "Fish (rui) 4 kg", 1650), ("2026-11-23", "Fish (rui) 4 kg", 1310),
    ("2026-11-25", "Fish (rui) 4 kg", 1680), ("2026-11-27", "Gas cylinder", 450),
]

# date, member name, method, amount, reference shown in the report
DEPOSITS = [
    ("2026-11-01", "Mahi Hasan", "cash", 2500, "CASH-BCE502EF"),
    ("2026-11-02", "Tanvir Ahmed", "bkash", 2000, "BK3D6E0022"),
    ("2026-11-03", "Rakib Islam", "cash", 3000, "CASH-7134A434"),
    ("2026-11-04", "Sabbir Rahman", "bkash", 1500, "BK1E97702F"),
    ("2026-11-05", "Nayeem Khan", "cash", 2500, "CASH-A7F8D9A5"),
    ("2026-11-06", "Arif Hossain", "bkash", 2000, "BK328A02D2"),
]

MEAL_DAYS = range(1, 30)  # 1-29 November
SPECIAL_DAY = 28          # the day shown in the report's "Daily meals" figure


def daily_counts(total, special):
    """Spread `total` meals over November so that 28 Nov gets `special`."""
    other_days = [d for d in MEAL_DAYS if d != SPECIAL_DAY]
    base, extra = divmod(total - special, len(other_days))
    counts = {d: base + (1 if i < extra else 0) for i, d in enumerate(other_days)}
    counts[SPECIAL_DAY] = special
    return counts


def main():
    create_app()
    db = Database()
    if db.query_one("SELECT id FROM members"):
        raise SystemExit(f"{db.path} already has members; move it away first to seed a fresh copy.")
    if date.today() < date(2026, 11, 29):
        raise SystemExit("Run this on or after 29 Nov 2026 (meals cannot be in the future).")

    members = MemberService()
    ids = {}
    for name, room, phone, _, _ in MEMBERS:
        ids[name] = members.register(name, room, phone).id
    db.execute("UPDATE members SET joined_on = ?", (JOINED_ON,))

    meals = MealService()
    for name, _, _, total, special in MEMBERS:
        for day, count in daily_counts(total, special).items():
            meals.record(ids[name], f"2026-11-{day:02d}", count)

    expenses = ExpenseService()
    for day, item, amount in EXPENSES:
        expenses.add(day, item, amount)

    payments = PaymentService()
    for day, name, method, amount, reference in DEPOSITS:
        deposit = payments.deposit(ids[name], amount, method, day)
        db.execute("UPDATE deposits SET reference = ? WHERE id = ?", (reference, deposit.id))

    print(f"Seeded {db.path}: {len(MEMBERS)} members, "
          f"{sum(m[3] for m in MEMBERS)} meals, {len(EXPENSES)} expenses, {len(DEPOSITS)} deposits.")


if __name__ == "__main__":
    main()
