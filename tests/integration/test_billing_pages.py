"""Billing page and dashboard with real data in SQLite."""
from datetime import date

from app.members.repository import Member, MemberRepository


def test_dashboard_and_billing_pages_load(client):
    assert client.get("/").status_code == 200
    assert client.get("/billing/").status_code == 200


def test_billing_page_switches_method(client):
    MemberRepository().add(Member("Mahi", "214", "01712345678", "2026-11-01"))
    page = client.get(f"/billing/?month={date.today():%Y-%m}&method=equal").data
    assert b"Equal share" in page and b"Mahi" in page
    assert b"Unknown billing method" in client.get("/billing/?method=zzz").data
