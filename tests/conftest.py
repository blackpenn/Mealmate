"""Shared pytest fixtures."""
import pytest

from app import create_app
from app.db import Database


@pytest.fixture
def app(tmp_path):
    """A fresh app with its own empty database file for every test."""
    Database.reset()
    app = create_app({"TESTING": True, "DATABASE": str(tmp_path / "test.db")})
    yield app
    Database.reset()


@pytest.fixture
def client(app):
    return app.test_client()


@pytest.fixture
def db(app):
    return Database()
