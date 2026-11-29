"""Bazar expenses: what the mess spent on food each day."""
from dataclasses import dataclass
from typing import Optional

from ..db import Database
from ..utils import month_prefix


@dataclass
class Expense:
    date: str
    item: str
    amount: float
    id: Optional[int] = None


def _to_expense(row):
    return Expense(id=row["id"], date=row["date"], item=row["item"], amount=row["amount"])


class ExpenseRepository:
    def __init__(self, db=None):
        self.db = db or Database()

    def add(self, expense):
        cur = self.db.execute(
            "INSERT INTO expenses (date, item, amount) VALUES (?, ?, ?)",
            (expense.date, expense.item, expense.amount))
        expense.id = cur.lastrowid
        return expense

    def delete(self, expense_id):
        return self.db.execute("DELETE FROM expenses WHERE id = ?", (expense_id,)).rowcount

    def list_month(self, year, month):
        rows = self.db.query(
            "SELECT * FROM expenses WHERE date LIKE ? ORDER BY date, id",
            (month_prefix(year, month) + "%",))
        return [_to_expense(r) for r in rows]

    def total_month(self, year, month):
        row = self.db.query_one(
            "SELECT COALESCE(SUM(amount), 0) AS total FROM expenses WHERE date LIKE ?",
            (month_prefix(year, month) + "%",))
        return row["total"]
