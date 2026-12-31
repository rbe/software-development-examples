"""With the folder `collection` beside the programs: `go build -o bin/ ./cmd/aimee-query`, `go test ./query` and `python3 -m pytest`; then `python3 aimee.py --notes collection search "terrace and not winter"`"""
import os
import shutil
import subprocess
import sys
import tempfile
from importlib.util import find_spec
from pathlib import Path

HERE = Path(__file__).resolve().parent
# The invented notes: beside this folder in the examples repository, three levels up in the book.
COLLECTION = next(HERE / up / "collection" for up in ("..", "../../..") if (HERE / up / "collection").is_dir())
failures = []

# What the parser looks like before the exercise.
QUERY_BEFORE = """// query = all
func (p *parser) query() (Node, error) {
	return p.all()
}
"""


def check(name, expected, found):
    if expected != found:
        failures.append(name)
    print("ok    " if expected == found else "FAILED", name)
    if expected != found:
        print(f"  expected: {expected!r}\n  found:    {found!r}")


def run(folder, *command):
    return subprocess.run(command, cwd=folder, capture_output=True, encoding="utf-8", timeout=300,
                          env={**os.environ, "PYTHONUTF8": "1", "PYTHONDONTWRITEBYTECODE": "1"})


def build(folder):
    result = run(folder, "go", "build", "-o", "bin/", "./cmd/aimee-query")
    check("the query program compiles", "", result.stderr)


def tree(folder, query):
    result = run(folder, str(folder / "bin" / "aimee-query"), "--tree", query)
    return (result.stdout + result.stderr).splitlines()[-1]


def names(folder, *words):
    lines = run(folder, sys.executable, "aimee.py", "--notes", "collection", "search", *words).stdout.splitlines()
    return [line.split(":")[0] for line in lines if line.startswith("2026-")]


def cut(text, first, last):
    """The text without the part from first up to last."""
    return text[:text.index(first)] + text[text.index(last):]


def on_the_way(folder):
    """The two runs in the middle, with only those files that a reader has at that point."""
    small = folder.parent / "small"
    (small / "query").mkdir(parents=True)
    shutil.copy(folder / "go.mod", small)
    for name in ("words.go", "error.go", "lexer.go"):
        shutil.copy(folder / "query" / name, small / "query")
    look = (folder / "query" / "look_test.go").read_text(encoding="utf-8")
    first = look[:look.index("func TestLookAtTree")]
    (small / "query" / "look_test.go").write_text(first, encoding="utf-8")
    result = run(small, "go", "test", "-v", "./query")
    pieces = [line.split(": ", 1)[1] for line in result.stdout.splitlines() if "look_test.go" in line]
    check("the tokens", ["{kind:0 text:terrace position:1}", "{kind:3 text:and position:9}", "{kind:5 text:not position:13}",
                         "{kind:0 text:winter position:17}", "{kind:1 text:2026-05 position:24}", "{kind:8 text: position:37}"], pieces)
    for name in ("node.go", "parser.go"):
        shutil.copy(folder / "query" / name, small / "query")
    (small / "query" / "look_test.go").write_text(look, encoding="utf-8")
    result = run(small, "go", "test", "-v", "-run", "Tree", "./query")
    check("the tree", True, "look_test.go:20: ((terrace and (not winter)) and since:2026-05)" in result.stdout)


def before_the_exercise(folder):
    path = folder / "query" / "parser.go"
    parser = path.read_text(encoding="utf-8")
    older = cut(parser, "// query = all {", "// all = part").replace("// all = part", QUERY_BEFORE + "\n// all = part")
    older = cut(older, "\tcase open:", "\tcase end:\n\t\treturn nil")
    path.write_text(older, encoding="utf-8")
    build(folder)
    check("before: the tests without or", 0, run(folder, "go", "test", "./query", "-run", "TestTree|TestMistakes$|TestMatch$|TestSplit").returncode)
    check("before: or", 'character 9: "or" does not fit here', tree(folder, "terrace or garden"))
    check("before: (", 'character 1: expected a word or a date, found "("', tree(folder, "(terrace garden)"))
    check("before: the new tests are red", 1, run(folder, "go", "test", "./query").returncode)
    path.write_text(parser, encoding="utf-8")


def query_language(folder):
    build(folder)
    result = run(folder, "go", "test", "./...")
    check("go test", 0, result.returncode)
    check("python3 -m pytest", "39 passed, 3 xfailed",
          run(folder, sys.executable, "-m", "pytest", "-q").stdout.splitlines()[-1].split(" in ")[0])

    boards, roof, winter = "2026-05-23-terrace-boards.txt", "2026-06-11-roof-cafe.txt", "2026-01-25-winter-terrace.txt"
    check("terrace", [winter, boards, roof], names(folder, "terrace"))
    check("without winter", [boards, roof], names(folder, "terrace", "and", "not", "winter"))
    check("since", [roof], names(folder, "terrace and not winter since:2026-06"))
    check("a wrong letter", [roof], names(folder, "tarrace since:2026-06"))
    for query, expected in (
        ("terrace and not winter since:2026-05", "((terrace and (not winter)) and since:2026-05)"),
        ("terrace and and winter", 'character 13: expected a word or a date, found "and"'),
        ("terrace since:2026-13", 'character 15: "2026-13" is not a date, write since:2026-05 or since:2026-05-14'),
        ("terrace sinse:2026-05", 'character 9: I do not know "sinse:", only "since:" and "before:"'),
        ("terrace and", "character 12: expected a word or a date, but the query ends here"),
        ("not (terrace", 'character 5: this "(" is never closed'),
        ("terrace or garden winter", "(terrace or (garden and winter))"),
        ("(terrace or garden) winter", "((terrace or garden) and winter)"),
        ("not terrace or garden", "((not terrace) or garden)"),
        ("not bank and terrace or bank", "(((not bank) and terrace) or bank)"),
        ("not bank and (terrace) or (bank)", "(((not bank) and terrace) or bank)"),
    ):
        check(query, expected, tree(folder, query))

    path = folder / "query" / "match.go"
    source = path.read_text(encoding="utf-8")
    path.write_text(cut(source, "\tcase Or:", "\t}\n\tpanic"), encoding="utf-8")
    check("a forgotten case panics", True, "panic: no rule for a node of type query.Or" in run(folder, "go", "test", "./query").stdout)
    path.write_text(source, encoding="utf-8")


def minus(folder):
    """Part D of the exercise: one possible change, only in the lexer."""
    path = folder / "query" / "lexer.go"
    source = path.read_text(encoding="utf-8")
    case = "\t\tcase '(':\n"
    path.write_text(source.replace(case, "\t\tcase '-':\n\t\t\tfound = append(found, token{not, \"-\", start + 1})\n" + case), encoding="utf-8")
    build(folder)
    check("-winter", "(terrace and (not winter))", tree(folder, "terrace -winter"))
    check("a hyphen in a word", "well-known", tree(folder, "well-known"))
    check("the tests from before", 0, run(folder, "go", "test", "./query").returncode)
    path.write_text(source, encoding="utf-8")


def small_programs(folder):
    def python(*words):
        return run(folder, sys.executable, *words).stdout
    check("small.py", "True\nFalse\nFalse\n", python("small.py"))
    check("pattern.py", "['2026-05']\n[]\n['2026-13']\n['river or garden']\n['river or (garden and tree']\n", python("pattern.py"))
    check("turing.py", "1011 -> 1100\n111 -> 1000\n", python("turing.py"))
    check("collatz.py", "Reached 1 after 111 steps\n", python("collatz.py", "27"))
    check("contrary.py", "Will it stop? False\nIt has stopped.\n", python("contrary.py"))
    path = folder / "contrary.py"
    path.write_text(path.read_text(encoding="utf-8").replace("return False", "return True"), encoding="utf-8")
    try:
        subprocess.run([sys.executable, "contrary.py"], cwd=folder, capture_output=True, timeout=2)
        check("contrary.py with True runs on", True, False)
    except subprocess.TimeoutExpired:
        check("contrary.py with True runs on", True, True)
    if shutil.which("rustc") is None:
        print("left out: rustc is missing")
        return
    found = run(folder, "rustc", "--edition", "2024", "forgotten.rs").stderr
    check("Rust names the forgotten case", True, "error[E0004]" in found and "`&Node::Or(_, _)` not covered" in found)


if shutil.which("go") is None or find_spec("pytest") is None:
    print("This test needs Go and pytest.")
    sys.exit(77)
with tempfile.TemporaryDirectory() as temporary:
    folder = Path(temporary) / "aimee"
    shutil.copytree(HERE, folder, ignore=shutil.ignore_patterns("__pycache__", "bin", "collection"))
    shutil.copytree(COLLECTION, folder / "collection")
    on_the_way(folder)
    before_the_exercise(folder)
    query_language(folder)
    minus(folder)
    small_programs(folder)
print("Failed:", ", ".join(failures) if failures else "nothing")
sys.exit(1 if failures else 0)
