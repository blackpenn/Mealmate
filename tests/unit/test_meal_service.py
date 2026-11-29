"""MealService with MOCKED repositories."""
from datetime import date, timedelta
from unittest.mock import create_autospec

import pytest

from app.errors import NotFoundError, ValidationError
from app.meals.repository import MealRepository
from app.meals.service import MealService
from app.members.repository import Member, MemberRepository

TODAY = date.today().isoformat()


@pytest.fixture
def repos():
    meals = create_autospec(MealRepository, instance=True)
    meals.upsert.side_effect = lambda e: e
    members = create_autospec(MemberRepository, instance=True)
    members.get.return_value = Member("Mahi", "214", "01712345678", "2026-11-01", id=1)
    return meals, members


def test_record_saves_entry(repos):
    meals, members = repos
    entry = MealService(meals, members).record(1, TODAY, "2")
    assert (entry.member_id, entry.date, entry.count) == (1, TODAY, 2)
    meals.upsert.assert_called_once()


@pytest.mark.parametrize("count", [-1, 4, "two", None])
def test_count_must_be_0_to_3(repos, count):
    with pytest.raises(ValidationError):
        MealService(*repos).record(1, TODAY, count)


def test_future_date_is_rejected(repos):
    tomorrow = (date.today() + timedelta(days=1)).isoformat()
    with pytest.raises(ValidationError, match="future"):
        MealService(*repos).record(1, tomorrow, 2)


def test_invalid_date_is_rejected(repos):
    with pytest.raises(ValidationError):
        MealService(*repos).record(1, "2026-02-30", 2)


def test_unknown_member(repos):
    meals, members = repos
    members.get.return_value = None
    with pytest.raises(NotFoundError):
        MealService(meals, members).record(99, TODAY, 1)
    meals.upsert.assert_not_called()


def test_inactive_member_cannot_get_meals(repos):
    meals, members = repos
    members.get.return_value.active = False
    with pytest.raises(ValidationError, match="inactive"):
        MealService(meals, members).record(1, TODAY, 1)


def test_monthly_totals_delegates_to_repository(repos):
    meals, members = repos
    meals.totals_by_member.return_value = {1: 50}
    assert MealService(meals, members).monthly_totals(2026, 11) == {1: 50}
