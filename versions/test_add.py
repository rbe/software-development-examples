from datetime import date
from unittest.mock import Mock

import aimee


class FixedDay(date):
    @classmethod
    def today(cls):
        return date(2026, 5, 14)


def test_add_puts_today_into_the_name(tmp_path, monkeypatch):
    monkeypatch.setattr(aimee, "date", FixedDay)
    name = aimee.add_note(tmp_path, "Water the lemon tree")
    assert name == "2026-05-14-water-the-lemon-tree.txt"


def test_add_calls_save(tmp_path, monkeypatch):
    save = Mock()
    monkeypatch.setattr(aimee, "save", save)
    aimee.add_note(tmp_path, "2026-05-14 Water the lemon tree")
    save.assert_called_once()


def test_add_writes_the_note(tmp_path):
    name = aimee.add_note(tmp_path, "2026-05-14 Water the lemon tree")
    text = (tmp_path / name).read_text(encoding="utf-8")
    assert text == "2026-05-14 Water the lemon tree\n"
