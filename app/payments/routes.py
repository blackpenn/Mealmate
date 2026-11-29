"""Web pages for the Deposits (payments) module."""
from flask import Blueprint, flash, redirect, render_template, request, url_for

from ..errors import NotFoundError, PaymentError, ValidationError
from ..members.service import MemberService
from ..utils import current_month, parse_month, today_str
from .gateways import PaymentGatewayFactory
from .service import PaymentService

bp = Blueprint("payments", __name__, url_prefix="/deposits")


@bp.get("/")
def list_deposits():
    month = request.args.get("month") or current_month()
    try:
        year, mon = parse_month(month)
    except ValidationError as e:
        flash(str(e), "danger")
        month = current_month()
        year, mon = parse_month(month)
    members = MemberService().list_members()
    names = {m.id: m.name for m in members}
    return render_template("payments/list.html", month=month, today=today_str(),
                           deposits=PaymentService().list_month(year, mon),
                           members=[m for m in members if m.active], names=names,
                           methods=PaymentGatewayFactory.methods())


@bp.post("/")
def add_deposit():
    form = request.form
    try:
        deposit = PaymentService().deposit(int(form.get("member_id", 0)), form.get("amount"),
                                           form.get("method"), form.get("date"))
        flash(f"Deposit saved, reference {deposit.reference}", "success")
    except (ValidationError, NotFoundError, PaymentError) as e:
        flash(str(e), "danger")
    return redirect(url_for("payments.list_deposits"))
