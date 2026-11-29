"""Deposits: repository on a real SQLite file + the web page."""
from app.members.repository import Member, MemberRepository
from app.payments.repository import Deposit, DepositRepository


def make_member():
    return MemberRepository().add(Member("Mahi", "214", "01712345678", "2026-11-01"))


def test_repository_totals_by_member(db):
    m = make_member()
    repo = DepositRepository()
    repo.add(Deposit(m.id, "2026-11-01", 1000, "cash", "CASH-1"))
    repo.add(Deposit(m.id, "2026-11-15", 500, "bkash", "BK1"))
    assert repo.totals_by_member(2026, 11) == {m.id: 1500}
    assert len(repo.list_month(2026, 11)) == 2


def test_deposit_page(client):
    make_member()
    assert client.get("/deposits/").status_code == 200
    page = client.post("/deposits/", data={"member_id": "1", "amount": "500", "method": "bkash",
                                           "date": "2026-11-02"}, follow_redirects=True)
    assert b"Deposit saved" in page.data
    page = client.post("/deposits/", data={"member_id": "1", "amount": "-5", "method": "cash",
                                           "date": "2026-11-02"}, follow_redirects=True)
    assert b"greater than 0" in page.data
    assert b"BK" in client.get("/deposits/?month=2026-11").data
    assert b"Invalid month" in client.get("/deposits/?month=x").data
