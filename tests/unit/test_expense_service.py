"""ExpenseService with a MOCKED repository."""
from unittest.mock import create_autospec

import pytest

from app.errors import NotFoundError, ValidationError
from app.expenses.repository import ExpenseRepository
from app.expenses.service import ExpenseService


@pytest.fixture
def repo():
    repo = create_autospec(ExpenseRepository, instance=True)
    repo.add.side_effect = lambda e: e
    return repo


def test_add_expense(repo):
    expense = ExpenseService(repo).add("2026-11-20", " Rice 10 kg ", "750.456")
    assert (expense.item, expense.amount) == ("Rice 10 kg", 750.46)
    repo.add.assert_called_once()


@pytest.mark.parametrize("day, item, amount", [
    ("2026-11-20", "Rice", 0),
    ("2026-11-20", "Rice", -50),
    ("2026-11-20", "Rice", "abc"),
    ("2026-11-20", "", 100),
    ("20-11-2026", "Rice", 100),
])
def test_add_rejects_bad_input(repo, day, item, amount):
    with pytest.raises(ValidationError):
        ExpenseService(repo).add(day, item, amount)
    repo.add.assert_not_called()


def test_delete_missing_expense(repo):
    repo.delete.return_value = 0
    with pytest.raises(NotFoundError):
        ExpenseService(repo).delete(5)


def test_total_month_is_rounded(repo):
    repo.total_month.return_value = 100.0049
    assert ExpenseService(repo).total_month(2026, 11) == 100.0
