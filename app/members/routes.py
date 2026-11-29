"""Web pages for the Members module."""
from flask import Blueprint, flash, redirect, render_template, request, url_for

from ..errors import NotFoundError, ValidationError
from .service import MemberService

bp = Blueprint("members", __name__, url_prefix="/members")


@bp.get("/")
def list_members():
    return render_template("members/list.html",
                           members=MemberService().list_members())


@bp.post("/")
def add_member():
    form = request.form
    try:
        member = MemberService().register(form.get("name"), form.get("room"),
                                          form.get("phone"))
        flash(f"Added {member.name}", "success")
    except ValidationError as e:
        flash(str(e), "danger")
    return redirect(url_for("members.list_members"))


@bp.post("/<int:member_id>/toggle")
def toggle_member(member_id):
    service = MemberService()
    try:
        member = service.get(member_id)
        if member.active:
            service.deactivate(member_id)
            flash(f"{member.name} is now inactive", "warning")
        else:
            service.activate(member_id)
            flash(f"{member.name} is active again", "success")
    except NotFoundError as e:
        flash(str(e), "danger")
    return redirect(url_for("members.list_members"))
