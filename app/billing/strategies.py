"""How the month's bazar cost is shared between members.

Design pattern: STRATEGY (behavioral)
-------------------------------------
Halls split the cost in different ways. Each way is a separate class with
the same `share_costs` method, and the BillingService is given one of them.
The manager can switch method at run time (from the Billing page) and a new
method can be added without touching BillingService.
"""
from abc import ABC, abstractmethod


class BillingStrategy(ABC):
    key = ""
    label = ""

    @abstractmethod
    def share_costs(self, total_expense, meals_by_member):
        """Return {member_id: cost} for the members in `meals_by_member`."""

    def meal_rate(self, total_expense, meals_by_member):
        total_meals = sum(meals_by_member.values())
        return round(total_expense / total_meals, 2) if total_meals else 0.0


class PerMealStrategy(BillingStrategy):
    """Standard mess system: meal rate = total cost / total meals;
    each member pays (their meals x meal rate)."""

    key = "per_meal"
    label = "Per meal (meal rate)"

    def share_costs(self, total_expense, meals_by_member):
        total_meals = sum(meals_by_member.values())
        if total_meals == 0:
            return {member_id: 0.0 for member_id in meals_by_member}
        rate = total_expense / total_meals  # unrounded, so totals stay exact
        return {member_id: round(meals * rate, 2)
                for member_id, meals in meals_by_member.items()}


class EqualShareStrategy(BillingStrategy):
    """Fixed-share system: everyone pays the same, whatever they ate."""

    key = "equal"
    label = "Equal share"

    def share_costs(self, total_expense, meals_by_member):
        if not meals_by_member:
            return {}
        share = round(total_expense / len(meals_by_member), 2)
        return {member_id: share for member_id in meals_by_member}


STRATEGIES = {s.key: s for s in (PerMealStrategy(), EqualShareStrategy())}


def get_strategy(key):
    try:
        return STRATEGIES[key]
    except KeyError:
        raise ValueError(f"Unknown billing method: {key!r}")
