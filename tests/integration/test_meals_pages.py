"""Meals: repository on a real SQLite file + the web page."""
from datetime import date

from app.meals.repository import MealEntry, MealRepository
from app.members.repository import Member, MemberRepository


def make_member():
    return MemberRepository().add(Member("Mahi", "214", "01712345678", "2026-11-01"))


def test_upsert_replaces_count_for_same_day(db):
    m = make_member()
    repo = MealRepository()
    repo.upsert(MealEntry(m.id, "2026-11-20", 2))
    repo.upsert(MealEntry(m.id, "2026-11-20", 3))
    assert repo.for_date("2026-11-20") == {m.id: 3}


def test_totals_only_count_the_month(db):
    m = make_member()
    repo = MealRepository()
    repo.upsert(MealEntry(m.id, "2026-11-01", 2))
    repo.upsert(MealEntry(m.id, "2026-11-30", 3))
    repo.upsert(MealEntry(m.id, "2026-12-01", 3))  # next month
    assert repo.totals_by_member(2026, 11) == {m.id: 5}


def test_save_meals_page(client):
    make_member()
    today = date.today().isoformat()
    assert client.get("/meals/").status_code == 200
    page = client.post("/meals/", data={"date": today, "count_1": "2"}, follow_redirects=True)
    assert b"Meals saved" in page.data
    page = client.post("/meals/", data={"date": today, "count_1": "7"}, follow_redirects=True)
    assert b"between 0 and 3" in page.data
    assert b"Invalid date" in client.get("/meals/?date=bad").data
