"""TDD: these tests were written before app/billing/strategies.py."""
import pytest

from app.billing.strategies import (EqualShareStrategy, PerMealStrategy,
                                    get_strategy)


class TestPerMealStrategy:
    def test_cost_is_meals_times_meal_rate(self):
        # 3000 Tk / 60 meals = 50 Tk per meal
        costs = PerMealStrategy().share_costs(3000, {1: 40, 2: 20})
        assert costs == {1: 2000.0, 2: 1000.0}

    def test_meal_rate(self):
        assert PerMealStrategy().meal_rate(3000, {1: 40, 2: 20}) == 50.0

    def test_meal_rate_is_rounded_to_two_decimals(self):
        assert PerMealStrategy().meal_rate(100, {1: 3}) == 33.33

    def test_costs_are_rounded_to_two_decimals(self):
        costs = PerMealStrategy().share_costs(100, {1: 1, 2: 2})
        assert costs == {1: 33.33, 2: 66.67}

    def test_no_meals_means_zero_cost_not_crash(self):
        # Added during code review of the billing PR (ZeroDivisionError bug)
        costs = PerMealStrategy().share_costs(500, {1: 0, 2: 0})
        assert costs == {1: 0.0, 2: 0.0}
        assert PerMealStrategy().meal_rate(500, {1: 0}) == 0.0

    def test_member_with_zero_meals_pays_nothing(self):
        assert PerMealStrategy().share_costs(900, {1: 30, 2: 0})[2] == 0.0


class TestEqualShareStrategy:
    def test_everyone_pays_the_same(self):
        costs = EqualShareStrategy().share_costs(3000, {1: 40, 2: 20, 3: 0})
        assert costs == {1: 1000.0, 2: 1000.0, 3: 1000.0}

    def test_no_members(self):
        assert EqualShareStrategy().share_costs(3000, {}) == {}


class TestGetStrategy:
    def test_returns_strategy_by_key(self):
        assert isinstance(get_strategy("per_meal"), PerMealStrategy)
        assert isinstance(get_strategy("equal"), EqualShareStrategy)

    def test_unknown_key(self):
        with pytest.raises(ValueError):
            get_strategy("lottery")
