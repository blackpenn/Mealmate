"""REST API tests through Flask's test client."""
from unittest.mock import patch


def create_member(client, name="Mahi", phone="01712345678"):
    return client.post("/api/members", json={"name": name, "room": "214", "phone": phone})


def test_full_month_flow(client):
    a = create_member(client).get_json()["id"]
    b = create_member(client, "Tanvir", "01812345678").get_json()["id"]
    for day, ca, cb in [("2026-11-01", 3, 1), ("2026-11-02", 2, 2)]:
        assert client.post("/api/meals", json={"member_id": a, "date": day, "count": ca}).status_code == 201
        assert client.post("/api/meals", json={"member_id": b, "date": day, "count": cb}).status_code == 201
    client.post("/api/expenses", json={"date": "2026-11-01", "item": "Rice", "amount": 600})
    client.post("/api/expenses", json={"date": "2026-11-02", "item": "Fish", "amount": 200})
    r = client.post("/api/deposits", json={"member_id": a, "amount": 1000, "method": "cash",
                                           "date": "2026-11-01"})
    assert r.status_code == 201 and r.get_json()["reference"].startswith("CASH-")

    report = client.get("/api/billing?month=2026-11").get_json()
    assert report["total_meals"] == 8
    assert report["total_expense"] == 800
    assert report["meal_rate"] == 100
    bills = {x["member_id"]: x for x in report["bills"]}
    assert bills[a]["cost"] == 500 and bills[a]["balance"] == 500
    assert bills[b]["cost"] == 300 and bills[b]["balance"] == -300

    equal = client.get("/api/billing?month=2026-11&method=equal").get_json()
    assert [x["cost"] for x in equal["bills"]] == [400, 400]


def test_list_and_get_members(client):
    create_member(client)
    assert len(client.get("/api/members").get_json()) == 1
    assert client.get("/api/members?active=true").status_code == 200
    assert client.get("/api/members/1").get_json()["name"] == "Mahi"


def test_meals_and_lists(client):
    create_member(client)
    client.post("/api/meals", json={"member_id": 1, "date": "2026-11-05", "count": 2})
    assert client.get("/api/meals?date=2026-11-05").get_json()["counts"] == [{"member_id": 1, "count": 2}]
    assert client.get("/api/expenses?month=2026-11").get_json() == {"expenses": [], "total": 0}
    assert client.get("/api/deposits?month=2026-11").get_json() == []


def test_validation_errors_return_400(client):
    r = client.post("/api/members", json={"name": "", "room": "1", "phone": "1"})
    assert r.status_code == 400 and "error" in r.get_json()
    assert client.post("/api/expenses", json={"date": "2026-11-01", "item": "x", "amount": -1}).status_code == 400
    assert client.get("/api/billing?month=2026-13").status_code == 400
    assert client.get("/api/billing?method=lottery").status_code == 400
    assert client.post("/api/members", data="not json").status_code == 400


def test_not_found_returns_404(client):
    assert client.get("/api/members/99").status_code == 404
    assert client.post("/api/meals", json={"member_id": 99, "date": "2026-11-01", "count": 1}).status_code == 404


def test_failed_bkash_payment_returns_402(client):
    create_member(client)
    # MOCK the third-party SDK so no real network call happens
    with patch("app.payments.gateways.BkashClient.create_payment",
               return_value={"statusCode": "2023", "statusMessage": "Insufficient Balance"}):
        r = client.post("/api/deposits", json={"member_id": 1, "amount": 500, "method": "bkash"})
    assert r.status_code == 402
    assert r.get_json()["error"] == "Insufficient Balance"
    assert client.get("/api/deposits").get_json() == []  # nothing saved
