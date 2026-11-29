"""Members: repository on a real SQLite file + the web pages."""
from app.members.repository import Member, MemberRepository


def add_member(client, name="Mahi", phone="01712345678"):
    return client.post("/members/", data={"name": name, "room": "214", "phone": phone},
                       follow_redirects=True)


def test_repository_add_get_and_filter(db):
    repo = MemberRepository()
    mahi = repo.add(Member("Mahi", "214", "01712345678", "2026-11-01"))
    repo.add(Member("Old", "101", "01812345678", "2026-01-01", active=False))
    assert repo.get(mahi.id).name == "Mahi"
    assert repo.find_by_phone("01712345678").id == mahi.id
    assert repo.get(999) is None
    assert len(repo.list_all()) == 2
    assert [m.name for m in repo.list_all(active_only=True)] == ["Mahi"]
    repo.set_active(mahi.id, False)
    assert repo.get(mahi.id).active is False


def test_members_page_loads(client):
    assert client.get("/members/").status_code == 200


def test_add_member_and_toggle(client):
    assert b"Added Mahi" in add_member(client).data
    assert b"now inactive" in client.post("/members/1/toggle", follow_redirects=True).data
    assert b"active again" in client.post("/members/1/toggle", follow_redirects=True).data
    assert b"not found" in client.post("/members/9/toggle", follow_redirects=True).data


def test_invalid_member_shows_error(client):
    page = client.post("/members/", data={"name": "X", "room": "1", "phone": "123"},
                       follow_redirects=True)
    assert b"11-digit" in page.data
