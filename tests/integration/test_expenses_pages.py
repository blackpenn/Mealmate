"""Bazar expenses: repository on a real SQLite file + the web page."""
from app.expenses.repository import Expense, ExpenseRepository


def test_repository_month_list_total_and_delete(db):
    repo = ExpenseRepository()
    rice = repo.add(Expense("2026-11-02", "Rice", 750))
    repo.add(Expense("2026-11-03", "Fish", 1200.5))
    repo.add(Expense("2026-10-31", "Old", 99))
    assert [e.item for e in repo.list_month(2026, 11)] == ["Rice", "Fish"]
    assert repo.total_month(2026, 11) == 1950.5
    assert repo.total_month(2025, 1) == 0
    assert repo.delete(rice.id) == 1
    assert repo.delete(rice.id) == 0


def test_expenses_add_and_delete(client):
    assert client.get("/expenses/").status_code == 200
    page = client.post("/expenses/", data={"date": "2026-11-02", "item": "Rice", "amount": "750"},
                       follow_redirects=True)
    assert b"Added Rice" in page.data
    page = client.post("/expenses/1/delete", data={"month": "2026-11"}, follow_redirects=True)
    assert b"Expense deleted" in page.data
    assert b"not found" in client.post("/expenses/1/delete", follow_redirects=True).data


def test_expense_errors(client):
    page = client.post("/expenses/", data={"date": "2026-11-02", "item": "x", "amount": "0"},
                       follow_redirects=True)
    assert b"greater than 0" in page.data
    assert b"Invalid month" in client.get("/expenses/?month=nope").data
