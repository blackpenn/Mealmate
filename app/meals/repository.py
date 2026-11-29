"""Meals: one row per member per day, holding how many meals they took (0-3)."""
from dataclasses import dataclass
from typing import Optional

from ..db import Database
from ..utils import month_prefix


@dataclass
class MealEntry:
    member_id: int
    date: str
    count: int
    id: Optional[int] = None


class MealRepository:
    def __init__(self, db=None):
        self.db = db or Database()

    def upsert(self, entry):
        """Insert, or replace the count if the member already has an entry that day."""
        self.db.execute(
            "INSERT INTO meals (member_id, date, count) VALUES (?, ?, ?) "
            "ON CONFLICT(member_id, date) DO UPDATE SET count = excluded.count",
            (entry.member_id, entry.date, entry.count))
        return entry

    def for_date(self, day):
        rows = self.db.query("SELECT member_id, count FROM meals WHERE date = ?", (day,))
        return {r["member_id"]: r["count"] for r in rows}

    def totals_by_member(self, year, month):
        rows = self.db.query(
            "SELECT member_id, SUM(count) AS total FROM meals "
            "WHERE date LIKE ? GROUP BY member_id",
            (month_prefix(year, month) + "%",))
        return {r["member_id"]: r["total"] for r in rows}
