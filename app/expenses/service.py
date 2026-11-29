"""Business rules for bazar expenses."""
from ..errors import NotFoundError, ValidationError
from ..utils import parse_date
from .repository import Expense, ExpenseRepository


class ExpenseService:
    def __init__(self, repo=None):
        self.repo = repo or ExpenseRepository()

    def add(self, day, item, amount):
        day = parse_date(day)
        item = (item or "").strip()
        if not item:
            raise ValidationError("Item description is required")
        try:
            amount = round(float(amount), 2)
        except (TypeError, ValueError):
            raise ValidationError("Amount must be a number")
        if amount <= 0:
            raise ValidationError("Amount must be greater than 0")
        return self.repo.add(Expense(date=day, item=item, amount=amount))

    def delete(self, expense_id):
        if self.repo.delete(expense_id) == 0:
            raise NotFoundError(f"Expense {expense_id} not found")

    def list_month(self, year, month):
        return self.repo.list_month(year, month)

    def total_month(self, year, month):
        return round(self.repo.total_month(year, month), 2)
