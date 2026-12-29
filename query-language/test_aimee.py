# The whole program, started the way a person starts it.
import subprocess
import sys
from pathlib import Path

PROGRAM = Path(__file__).parent / "aimee.py"


def aimee(folder, *words):
    command = [sys.executable, str(PROGRAM), "--notes", str(folder), *words]
    return subprocess.run(command, capture_output=True, encoding="utf-8")


def test_add_then_search(tmp_path):
    added = aimee(tmp_path, "add", "2026-05-14 The ladder is in the shed.")
    assert added.returncode == 0

    found = aimee(tmp_path, "search", "LADDER")
    assert "The ladder is in the shed." in found.stdout
    assert "Found: 1" in found.stdout


def test_missing_folder(tmp_path):
    result = aimee(tmp_path / "nowhere", "list")
    assert result.returncode == 1
    assert "I cannot find the folder" in result.stderr


def test_an_unknown_command_shows_the_usage(tmp_path):
    result = aimee(tmp_path, "serach", "ladder")
    assert result.returncode == 1
    assert "search WORD..." in result.stderr
