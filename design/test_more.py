# Solution of the exercise. Save it as test_more.py, so that pytest finds it.
import pytest

import aimee


def test_two_notes_with_the_same_title(tmp_path):
    first = aimee.add_note(tmp_path, "2026-05-14 Water the lemon tree")
    second = aimee.add_note(tmp_path, "2026-05-14 Water the lemon tree")
    assert first != second
    assert len(list(tmp_path.iterdir())) == 2


def test_an_empty_note_is_refused(tmp_path):
    with pytest.raises(SystemExit):
        aimee.add_note(tmp_path, "   ")
    assert list(tmp_path.iterdir()) == []
