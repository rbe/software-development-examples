"""Runs the tests of all chapters, or of those you name: python3 test.py first-program"""
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
SKIPPED = 77

names = sys.argv[1:] or sorted(path.parent.name for path in ROOT.glob("*/test.py"))
failed = []
for name in names:
    print(f"== {name}", flush=True)
    code = subprocess.run([sys.executable, "test.py"], cwd=ROOT / name).returncode
    if code == SKIPPED:
        print(f"-- {name} skipped", flush=True)
    elif code:
        failed.append(name)
sys.exit("Failed: " + ", ".join(failed) if failed else 0)
