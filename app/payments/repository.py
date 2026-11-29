"""Deposits: money a member has paid into the mess."""
from dataclasses import dataclass
from typing import Optional

from ..db import Database
from ..utils import month_prefix


@dataclass
class Deposit:
    member_id: int
    date: str
    amount: float
    method: str
    reference: str
    id: Optional[int] = None


def _to_deposit(row):
    return Deposit(id=row["id"], member_id=row["member_id"], date=row["date"],
                   amount=row["amount"], method=row["method"], reference=row["reference"])


class DepositRepository:
    def __init__(self, db=None):
        self.db = db or Database()

    def add(self, deposit):
        cur = self.db.execute(
            "INSERT INTO deposits (member_id, date, amount, method, reference) "
            "VALUES (?, ?, ?, ?, ?)",
            (deposit.member_id, deposit.date, deposit.amount, deposit.method,
             deposit.reference))
        deposit.id = cur.lastrowid
        return deposit

    def list_month(self, year, month):
        rows = self.db.query(
            "SELECT * FROM deposits WHERE date LIKE ? ORDER BY date, id",
            (month_prefix(year, month) + "%",))
        return [_to_deposit(r) for r in rows]

    def totals_by_member(self, year, month):
        rows = self.db.query(
            "SELECT member_id, SUM(amount) AS total FROM deposits "
            "WHERE date LIKE ? GROUP BY member_id",
            (month_prefix(year, month) + "%",))
        return {r["member_id"]: r["total"] for r in rows}
