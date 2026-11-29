"""Business rules for members (validation lives here, not in the routes)."""
import re

from ..errors import NotFoundError, ValidationError
from ..utils import today_str
from .repository import Member, MemberRepository

# Bangladeshi mobile number: 11 digits, starts with 013-019
PHONE_PATTERN = re.compile(r"^01[3-9]\d{8}$")


class MemberService:
    def __init__(self, repo=None):
        self.repo = repo or MemberRepository()

    def register(self, name, room, phone):
        name = (name or "").strip()
        room = (room or "").strip()
        phone = (phone or "").strip()
        if not name:
            raise ValidationError("Name is required")
        if not room:
            raise ValidationError("Room is required")
        if not PHONE_PATTERN.match(phone):
            raise ValidationError("Phone must be an 11-digit BD number, e.g. 01712345678")
        if self.repo.find_by_phone(phone):
            raise ValidationError("A member with this phone already exists")
        return self.repo.add(Member(name=name, room=room, phone=phone,
                                    joined_on=today_str()))

    def get(self, member_id):
        member = self.repo.get(member_id)
        if member is None:
            raise NotFoundError(f"Member {member_id} not found")
        return member

    def list_members(self, active_only=False):
        return self.repo.list_all(active_only=active_only)

    def deactivate(self, member_id):
        self.get(member_id)  # raises NotFoundError if missing
        self.repo.set_active(member_id, False)

    def activate(self, member_id):
        self.get(member_id)
        self.repo.set_active(member_id, True)
