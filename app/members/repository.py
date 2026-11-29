"""Members: data class + repository (all SQL for members lives here)."""
from dataclasses import dataclass
from typing import Optional

from ..db import Database


@dataclass
class Member:
    name: str
    room: str
    phone: str
    joined_on: str
    active: bool = True
    id: Optional[int] = None


def _to_member(row):
    return Member(id=row["id"], name=row["name"], room=row["room"],
                  phone=row["phone"], joined_on=row["joined_on"],
                  active=bool(row["active"]))


class MemberRepository:
    def __init__(self, db=None):
        self.db = db or Database()

    def add(self, member):
        cur = self.db.execute(
            "INSERT INTO members (name, room, phone, active, joined_on) "
            "VALUES (?, ?, ?, ?, ?)",
            (member.name, member.room, member.phone, int(member.active),
             member.joined_on))
        member.id = cur.lastrowid
        return member

    def get(self, member_id):
        row = self.db.query_one("SELECT * FROM members WHERE id = ?", (member_id,))
        return _to_member(row) if row else None

    def find_by_phone(self, phone):
        row = self.db.query_one("SELECT * FROM members WHERE phone = ?", (phone,))
        return _to_member(row) if row else None

    def list_all(self, active_only=False):
        sql = "SELECT * FROM members"
        if active_only:
            sql += " WHERE active = 1"
        return [_to_member(r) for r in self.db.query(sql + " ORDER BY room, name")]

    def set_active(self, member_id, active):
        self.db.execute("UPDATE members SET active = ? WHERE id = ?",
                        (int(active), member_id))
