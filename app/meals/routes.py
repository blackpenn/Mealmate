"""Web page for the Meals module: pick a date, enter every member's meal count."""
from flask import Blueprint, flash, redirect, render_template, request, url_for

from ..errors import NotFoundError, ValidationError
from ..members.service import MemberService
from ..utils import today_str
from .service import MealService

bp = Blueprint("meals", __name__, url_prefix="/meals")


@bp.get("/")
def meal_entry():
    day = request.args.get("date") or today_str()
    try:
        counts = MealService().counts_for_date(day)
    except ValidationError as e:
        flash(str(e), "danger")
        day, counts = today_str(), {}
    members = MemberService().list_members(active_only=True)
    return render_template("meals/entry.html", day=day, members=members, counts=counts)


@bp.post("/")
def save_meals():
    day = request.form.get("date")
    service = MealService()
    errors = 0
    for key, value in request.form.items():
        if key.startswith("count_"):
            member_id = int(key.removeprefix("count_"))
            try:
                service.record(member_id, day, value or 0)
            except (ValidationError, NotFoundError) as e:
                errors += 1
                flash(str(e), "danger")
    if not errors:
        flash(f"Meals saved for {day}", "success")
    return redirect(url_for("meals.meal_entry", date=day))
