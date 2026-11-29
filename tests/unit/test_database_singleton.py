"""The Database class must behave as a Singleton."""
from app.db import Database


def test_same_instance_everywhere(tmp_path):
    Database.reset()
    first = Database(str(tmp_path / "a.db"))
    second = Database()  # no path given, still the same object
    assert first is second
    Database.reset()


def test_reset_creates_a_new_instance(tmp_path):
    Database.reset()
    first = Database(str(tmp_path / "a.db"))
    Database.reset()
    second = Database(str(tmp_path / "b.db"))
    assert first is not second
    assert second.path.endswith("b.db")
    Database.reset()


def test_schema_is_created(tmp_path):
    Database.reset()
    db = Database(str(tmp_path / "a.db"))
    tables = {r["name"] for r in db.query("SELECT name FROM sqlite_master WHERE type='table'")}
    assert {"members", "meals", "expenses", "deposits"} <= tables
    Database.reset()
