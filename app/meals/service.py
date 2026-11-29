"""Business rules for recording daily meals."""
from datetime import date

from ..errors import NotFoundError, ValidationError
from ..members.repository import MemberRepository
from ..utils import parse_date
from .repository import MealEntry, MealRepository

MAX_MEALS_PER_DAY = 3  # breakfast, lunch, dinner


class MealService:
    def __init__(self, meal_repo=None, member_repo=None):
        self.meal_repo = meal_repo or MealRepository()
        self.member_repo = member_repo or MemberRepository()

    def record(self, member_id, day, count):
        day = parse_date(day)
        if day > date.today().isoformat():
            raise ValidationError("Cannot record meals for a future date")
        try:
            count = int(count)
        except (TypeError, ValueError):
            raise ValidationError("Meal count must be a whole number")
        if not 0 <= count <= MAX_MEALS_PER_DAY:
            raise ValidationError(f"Meal count must be between 0 and {MAX_MEALS_PER_DAY}")
        member = self.member_repo.get(member_id)
        if member is None:
            raise NotFoundError(f"Member {member_id} not found")
        if not member.active:
            raise ValidationError(f"{member.name} is inactive")
        return self.meal_repo.upsert(MealEntry(member_id=member_id, date=day, count=count))

    def counts_for_date(self, day):
        return self.meal_repo.for_date(parse_date(day))

    def monthly_totals(self, year, month):
        return self.meal_repo.totals_by_member(year, month)
