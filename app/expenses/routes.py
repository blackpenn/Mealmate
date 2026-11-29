"""Web pages for the Bazar (expenses) module."""
from flask import Blueprint, flash, redirect, render_template, request, url_for

from ..errors import NotFoundError, ValidationError
from ..utils import current_month, parse_month, today_str
from .service import ExpenseService

bp = Blueprint("expenses", __name__, url_prefix="/expenses")


@bp.get("/")
def list_expenses():
    month = request.args.get("month") or current_month()
    try:
        year, mon = parse_month(month)
    except ValidationError as e:
        flash(str(e), "danger")
        month = current_month()
        year, mon = parse_month(month)
    service = ExpenseService()
    return render_template("expenses/list.html", month=month, today=today_str(),
                           expenses=service.list_month(year, mon),
                           total=service.total_month(year, mon))


@bp.post("/")
def add_expense():
    form = request.form
    try:
        expense = ExpenseService().add(form.get("date"), form.get("item"), form.get("amount"))
        flash(f"Added {expense.item} ({expense.amount:.2f} Tk)", "success")
        month = expense.date[:7]
    except ValidationError as e:
        flash(str(e), "danger")
        month = current_month()
    return redirect(url_for("expenses.list_expenses", month=month))


@bp.post("/<int:expense_id>/delete")
def delete_expense(expense_id):
    try:
        ExpenseService().delete(expense_id)
        flash("Expense deleted", "warning")
    except NotFoundError as e:
        flash(str(e), "danger")
    return redirect(url_for("expenses.list_expenses", month=request.form.get("month")))
