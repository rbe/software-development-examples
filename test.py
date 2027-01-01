"""Runs the tests of all chapters, or of those you name: python3 test.py first-program

python3 test.py 2/4 runs every fourth chapter, from the second one on. GitHub shares the work of its machines this way.
"""
import re
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
SKIPPED = 77

names = sys.argv[1:]
part = re.fullmatch(r"(\d+)/(\d+)", names[0]) if names else None
if part or not names:
    names = sorted(path.parent.name for path in ROOT.glob("*/test.py"))
if part:
    first, parts = map(int, part.groups())
    names = names[first - 1::parts]
failed = []
for name in names:
    print(f"== {name}", flush=True)
    code = subprocess.run([sys.executable, "test.py"], cwd=ROOT / name).returncode
    if code == SKIPPED:
        print(f"-- {name} skipped", flush=True)
    elif code:
        failed.append(name)
sys.exit("Failed: " + ", ".join(failed) if failed else 0)
