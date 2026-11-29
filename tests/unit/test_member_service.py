"""MemberService with a MOCKED repository."""
from unittest.mock import create_autospec

import pytest

from app.errors import NotFoundError, ValidationError
from app.members.repository import Member, MemberRepository
from app.members.service import MemberService


@pytest.fixture
def repo():
    repo = create_autospec(MemberRepository, instance=True)
    repo.find_by_phone.return_value = None
    repo.add.side_effect = lambda m: m
    return repo


def test_register_saves_a_trimmed_member(repo):
    member = MemberService(repo).register("  Mahi ", " 214 ", "01712345678")
    repo.add.assert_called_once()
    assert (member.name, member.room, member.phone) == ("Mahi", "214", "01712345678")
    assert member.active is True


@pytest.mark.parametrize("name, room, phone", [
    ("", "214", "01712345678"),        # no name
    ("Mahi", "  ", "01712345678"),     # no room
    ("Mahi", "214", "12345"),          # too short
    ("Mahi", "214", "01212345678"),    # 012 is not a valid operator
    ("Mahi", "214", None),
])
def test_register_rejects_bad_input(repo, name, room, phone):
    with pytest.raises(ValidationError):
        MemberService(repo).register(name, room, phone)
    repo.add.assert_not_called()


def test_register_rejects_duplicate_phone(repo):
    repo.find_by_phone.return_value = Member("Old", "101", "01712345678", "2026-01-01", id=9)
    with pytest.raises(ValidationError, match="already exists"):
        MemberService(repo).register("Mahi", "214", "01712345678")


def test_get_missing_member_raises(repo):
    repo.get.return_value = None
    with pytest.raises(NotFoundError):
        MemberService(repo).get(42)


def test_deactivate_and_activate(repo):
    repo.get.return_value = Member("Mahi", "214", "01712345678", "2026-11-01", id=1)
    service = MemberService(repo)
    service.deactivate(1)
    repo.set_active.assert_called_with(1, False)
    service.activate(1)
    repo.set_active.assert_called_with(1, True)


def test_list_members_passes_filter(repo):
    MemberService(repo).list_members(active_only=True)
    repo.list_all.assert_called_once_with(active_only=True)
