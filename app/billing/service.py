"""Monthly billing: combines members, meals, expenses and deposits."""
from dataclasses import dataclass, field

from ..expenses.repository import ExpenseRepository
from ..meals.repository import MealRepository
from ..members.repository import MemberRepository
from ..payments.repository import DepositRepository
from .strategies import PerMealStrategy


@dataclass
class MemberBill:
    member_id: int
    name: str
    room: str
    meals: int
    cost: float
    deposit: float

    @property
    def balance(self):
        """Positive = mess owes the member; negative = member must pay."""
        return round(self.deposit - self.cost, 2)


@dataclass
class MonthlyReport:
    year: int
    month: int
    method: str
    total_meals: int
    total_expense: float
    meal_rate: float
    bills: list = field(default_factory=list)

    @property
    def total_deposit(self):
        return round(sum(b.deposit for b in self.bills), 2)


class BillingService:
    def __init__(self, member_repo=None, meal_repo=None, expense_repo=None,
                 deposit_repo=None, strategy=None):
        self.member_repo = member_repo or MemberRepository()
        self.meal_repo = meal_repo or MealRepository()
        self.expense_repo = expense_repo or ExpenseRepository()
        self.deposit_repo = deposit_repo or DepositRepository()
        self.strategy = strategy or PerMealStrategy()

    def set_strategy(self, strategy):
        self.strategy = strategy

    def monthly_report(self, year, month):
        meals = self.meal_repo.totals_by_member(year, month)
        deposits = self.deposit_repo.totals_by_member(year, month)
        total_expense = round(self.expense_repo.total_month(year, month), 2)

        # Bill every active member, plus inactive ones who ate or paid this month
        members = [m for m in self.member_repo.list_all()
                   if m.active or m.id in meals or m.id in deposits]
        meals_by_member = {m.id: meals.get(m.id, 0) for m in members}
        costs = self.strategy.share_costs(total_expense, meals_by_member)

        bills = [MemberBill(member_id=m.id, name=m.name, room=m.room,
                            meals=meals_by_member[m.id], cost=costs.get(m.id, 0.0),
                            deposit=round(deposits.get(m.id, 0.0), 2))
                 for m in members]
        return MonthlyReport(year=year, month=month, method=self.strategy.key,
                             total_meals=sum(meals_by_member.values()),
                             total_expense=total_expense,
                             meal_rate=self.strategy.meal_rate(total_expense, meals_by_member),
                             bills=bills)
