"""`python3 strokes.py`; `python3 five.py`; the script of `undo.html` in Node.js, with a small stand-in for the page; the syntax of `pointing.js`"""
import os
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
failures = []

STROKES = """ 9.36 s  click into the field, type, click the button
 7.94 s  click into the field, type, press Enter
 4.64 s  the cursor is in the field already, press Enter
"""
FIVE = """ 1 people: equal 31%, mixed 31%
 3 people: equal 67%, mixed 55%
 5 people: equal 84%, mixed 66%
10 people: equal 98%, mixed 81%
15 people: equal 100%, mixed 90%
1000 groups of five, mixed: from 45% to 95%
"""
# A page with just enough in it for undo.js: elements that keep their children and their click.
PAGE = """
const element = () => ({
  children: [], textContent: "",
  append(...parts) { this.children.push(...parts); },
  replaceChildren(...parts) { this.children = parts; },
  addEventListener(_, action) { this.click = action; },
});
const parts = { "#list": element(), "#message": element() };
globalThis.document = { querySelector: (name) => parts[name], createElement: element };
const list = () => parts["#list"].children.map((item) => item.children[0].trim()).join("; ");
const message = () => parts["#message"].children[0];
"""
STEPS = """
console.log(list());
parts["#list"].children[1].children[1].click();
console.log(list() + " | " + message());
parts["#message"].children[1].click();
console.log(list() + " | " + message());
"""
UNDO = """Mila: nuts; Jonte: milk; Aylin: sesame
Mila: nuts; Aylin: sesame | "Jonte: milk" is deleted. 
Mila: nuts; Jonte: milk; Aylin: sesame | "Jonte: milk" is back.
"""


def check(name, expected, found):
    if expected != found:
        failures.append(name)
    print("ok    " if expected == found else "FAILED", name)
    if expected != found:
        print(f"  expected: {expected!r}\n  found:    {found!r}")


def run(folder, *command):
    return subprocess.run(command, cwd=folder, capture_output=True, encoding="utf-8", timeout=60,
                          env={**os.environ, "PYTHONUTF8": "1"})


if not shutil.which("node"):
    print("skipped: node is missing")
    sys.exit(77)
with tempfile.TemporaryDirectory() as temporary:
    copy = Path(temporary).resolve() / "code"
    shutil.copytree(HERE, copy)
    check("strokes.py", STROKES, run(copy, sys.executable, "strokes.py").stdout)
    check("five.py", FIVE, run(copy, sys.executable, "five.py").stdout)
    (copy / "all.js").write_text(PAGE + (copy / "undo.js").read_text(encoding="utf-8") + STEPS, encoding="utf-8")
    check("undo.js deletes and brings back", UNDO, run(copy, "node", "all.js").stdout)
    check("pointing.js has no syntax error", 0, run(copy, "node", "--check", "pointing.js").returncode)
    for page in ("undo.html", "pointing.html"):
        script = page.replace(".html", ".js")
        check(f"{page} loads {script}", True, f'src="{script}"' in (copy / page).read_text(encoding="utf-8"))
sys.exit(f"{len(failures)} failed" if failures else 0)
