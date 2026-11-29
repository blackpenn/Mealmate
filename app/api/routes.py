"""JSON REST API, documented with OpenAPI 3 (openapi.yaml) and Swagger UI.

Open http://127.0.0.1:5000/api/docs to read and try every endpoint.
tests/integration/test_openapi_contract.py fails if this file and
openapi.yaml ever disagree.
"""
from dataclasses import asdict
from pathlib import Path

from flask import Blueprint, Response, jsonify, render_template, request

from ..billing.service import BillingService
from ..billing.strategies import get_strategy
from ..errors import NotFoundError, PaymentError, ValidationError
from ..expenses.service import ExpenseService
from ..meals.service import MealService
from ..members.service import MemberService
from ..payments.service import PaymentService
from ..utils import current_month, parse_month, today_str

bp = Blueprint("api", __name__, url_prefix="/api")
SPEC_PATH = Path(__file__).with_name("openapi.yaml")


# ---------- error handling: exceptions become JSON with the right status ----------
@bp.errorhandler(ValidationError)
def _bad_request(e):
    return jsonify(error=str(e)), 400


@bp.errorhandler(NotFoundError)
def _not_found(e):
    return jsonify(error=str(e)), 404


@bp.errorhandler(PaymentError)
def _payment_failed(e):
    return jsonify(error=str(e)), 402


def _body():
    data = request.get_json(silent=True)
    if not isinstance(data, dict):
        raise ValidationError("Request body must be a JSON object")
    return data


def _month_arg():
    return parse_month(request.args.get("month") or current_month())


# ---------- documentation ----------
@bp.get("/openapi.yaml")
def openapi_spec():
    return Response(SPEC_PATH.read_text(encoding="utf-8"), mimetype="application/yaml")


@bp.get("/docs")
def swagger_ui():
    return render_template("api/swagger.html")


# ---------- members ----------
@bp.get("/members")
def api_list_members():
    active_only = request.args.get("active") == "true"
    return jsonify([asdict(m) for m in MemberService().list_members(active_only)])


@bp.post("/members")
def api_create_member():
    data = _body()
    member = MemberService().register(data.get("name"), data.get("room"), data.get("phone"))
    return jsonify(asdict(member)), 201


@bp.get("/members/<int:member_id>")
def api_get_member(member_id):
    return jsonify(asdict(MemberService().get(member_id)))


# ---------- meals ----------
@bp.get("/meals")
def api_meals_for_date():
    day = request.args.get("date") or today_str()
    counts = MealService().counts_for_date(day)
    return jsonify(date=day, counts=[{"member_id": k, "count": v} for k, v in counts.items()])


@bp.post("/meals")
def api_record_meal():
    data = _body()
    entry = MealService().record(data.get("member_id"), data.get("date"), data.get("count"))
    return jsonify(asdict(entry)), 201


# ---------- expenses ----------
@bp.get("/expenses")
def api_list_expenses():
    year, mon = _month_arg()
    service = ExpenseService()
    return jsonify(expenses=[asdict(e) for e in service.list_month(year, mon)],
                   total=service.total_month(year, mon))


@bp.post("/expenses")
def api_add_expense():
    data = _body()
    expense = ExpenseService().add(data.get("date"), data.get("item"), data.get("amount"))
    return jsonify(asdict(expense)), 201


# ---------- deposits ----------
@bp.get("/deposits")
def api_list_deposits():
    year, mon = _month_arg()
    return jsonify([asdict(d) for d in PaymentService().list_month(year, mon)])


@bp.post("/deposits")
def api_add_deposit():
    data = _body()
    deposit = PaymentService().deposit(data.get("member_id"), data.get("amount"),
                                       data.get("method"), data.get("date"))
    return jsonify(asdict(deposit)), 201


# ---------- billing ----------
@bp.get("/billing")
def api_billing():
    year, mon = _month_arg()
    try:
        strategy = get_strategy(request.args.get("method") or "per_meal")
    except ValueError as e:
        raise ValidationError(str(e))
    report = BillingService(strategy=strategy).monthly_report(year, mon)
    return jsonify(
        month=f"{year:04d}-{mon:02d}", method=report.method,
        total_meals=report.total_meals, total_expense=report.total_expense,
        meal_rate=report.meal_rate, total_deposit=report.total_deposit,
        bills=[{**asdict(b), "balance": b.balance} for b in report.bills])
