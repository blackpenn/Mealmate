"""BillingService with every repository MOCKED: no database is touched."""
from unittest.mock import create_autospec

import pytest

from app.billing.service import BillingService
from app.billing.strategies import EqualShareStrategy
from app.expenses.repository import ExpenseRepository
from app.meals.repository import MealRepository
from app.members.repository import Member, MemberRepository
from app.payments.repository import DepositRepository


def member(id, name, active=True):
    return Member(id=id, name=name, room=str(100 + id), phone="0171234567" + str(id),
                  joined_on="2026-11-01", active=active)


@pytest.fixture
def repos():
    members = create_autospec(MemberRepository, instance=True)
    meals = create_autospec(MealRepository, instance=True)
    expenses = create_autospec(ExpenseRepository, instance=True)
    deposits = create_autospec(DepositRepository, instance=True)
    members.list_all.return_value = [member(1, "Mahi"), member(2, "Tanvir")]
    meals.totals_by_member.return_value = {1: 40, 2: 20}
    expenses.total_month.return_value = 3000.0
    deposits.totals_by_member.return_value = {1: 2500.0}
    return members, meals, expenses, deposits


def service(repos, strategy=None):
    members, meals, expenses, deposits = repos
    return BillingService(members, meals, expenses, deposits, strategy=strategy)


def test_report_uses_per_meal_strategy_by_default(repos):
    report = service(repos).monthly_report(2026, 11)
    assert report.method == "per_meal"
    assert report.total_meals == 60
    assert report.total_expense == 3000.0
    assert report.meal_rate == 50.0
    bills = {b.member_id: b for b in report.bills}
    assert bills[1].cost == 2000.0 and bills[1].balance == 500.0
    assert bills[2].cost == 1000.0 and bills[2].balance == -1000.0


def test_repositories_are_asked_for_the_right_month(repos):
    service(repos).monthly_report(2026, 11)
    _, meals, expenses, deposits = repos
    meals.totals_by_member.assert_called_once_with(2026, 11)
    expenses.total_month.assert_called_once_with(2026, 11)
    deposits.totals_by_member.assert_called_once_with(2026, 11)


def test_strategy_can_be_switched_at_runtime(repos):
    billing = service(repos)
    billing.set_strategy(EqualShareStrategy())
    report = billing.monthly_report(2026, 11)
    assert report.method == "equal"
    assert [b.cost for b in report.bills] == [1500.0, 1500.0]


def test_inactive_member_without_meals_is_not_billed(repos):
    members, *_ = repos
    members.list_all.return_value = [member(1, "Mahi"), member(2, "Tanvir"),
                                     member(3, "Left", active=False)]
    report = service(repos).monthly_report(2026, 11)
    assert [b.member_id for b in report.bills] == [1, 2]


def test_inactive_member_who_ate_this_month_is_still_billed(repos):
    members, meals, *_ = repos
    members.list_all.return_value = [member(1, "Mahi"), member(3, "Left", active=False)]
    meals.totals_by_member.return_value = {1: 30, 3: 10}
    report = service(repos).monthly_report(2026, 11)
    assert {b.member_id for b in report.bills} == {1, 3}


def test_total_deposit(repos):
    assert service(repos).monthly_report(2026, 11).total_deposit == 2500.0
