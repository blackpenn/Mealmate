"""Web page for the Monthly Billing module (and the dashboard summary)."""
from flask import Blueprint, flash, render_template, request

from ..errors import ValidationError
from ..utils import current_month, parse_month
from .service import BillingService
from .strategies import STRATEGIES, get_strategy

bp = Blueprint("billing", __name__, url_prefix="/billing")


@bp.get("/")
def report():
    month = request.args.get("month") or current_month()
    method = request.args.get("method") or "per_meal"
    try:
        year, mon = parse_month(month)
        strategy = get_strategy(method)
    except (ValidationError, ValueError) as e:
        flash(str(e), "danger")
        month, method = current_month(), "per_meal"
        year, mon = parse_month(month)
        strategy = get_strategy(method)
    service = BillingService()
    service.set_strategy(strategy)
    return render_template("billing/report.html", month=month, method=method,
                           strategies=STRATEGIES.values(),
                           report=service.monthly_report(year, mon))


def dashboard_summary():
    year, mon = parse_month(current_month())
    report = BillingService().monthly_report(year, mon)
    return {
        "month": current_month(),
        "members": len(report.bills),
        "total_meals": report.total_meals,
        "total_expense": report.total_expense,
        "meal_rate": report.meal_rate,
        "total_deposit": report.total_deposit,
        "cash_in_hand": round(report.total_deposit - report.total_expense, 2),
    }
