"""With the folder `collection` in `../aimee`: `racket query.rkt ../aimee/collection "(and terrace (not winter))"` and `racket saved.rkt`; then `rustc --edition 2024 show.rs`"""
import ast
import os
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
# The invented notes: beside this folder in the examples repository, three levels up in the book.
COLLECTION = next(HERE / up / "collection" for up in ("..", "../../..") if (HERE / up / "collection").is_dir())
BOARDS, ROOF, GARDEN = "2026-05-23-terrace-boards.txt", "2026-06-11-roof-cafe.txt", "2026-05-14-beer-garden.txt"
failures = []

# The first version of the macro, which the chapter repairs.
FAULTY = """#lang racket
(provide show)

(define-syntax-rule (show code)
  (begin
    (printf "~s = ~s\\n" 'code code)
    code))
"""


def check(name, expected, found):
    if expected != found:
        failures.append(name)
    print("ok    " if expected == found else "FAILED", name)
    if expected != found:
        print(f"  expected: {expected!r}\n  found:    {found!r}")


def run(folder, *command, text=None):
    return subprocess.run(command, cwd=folder, input=text, capture_output=True, encoding="utf-8", timeout=300,
                          env={**os.environ, "PYTHONUTF8": "1"})


def query(folder, text):
    return run(folder, "racket", "query.rkt", "../aimee/collection", text)


def talk(folder, *lines):
    """Types the lines into the REPL and returns everything it answers, without the prompts."""
    result = run(folder, "racket", text="\n".join(lines) + "\n")
    answers = [line.lstrip("> ") for line in (result.stdout + result.stderr).splitlines()[1:]]
    return [answer for answer in answers if answer]


def conversation(folder):
    check("numbers", ["3", "30", "7", "'(+ 3 4)", "'+", "'(3 4)", "'(* 3 4)", "12"],
          talk(folder, "(+ 1 2)", "(* (+ 1 2) 10)", "(define sum '(+ 3 4))", "(eval sum)", "sum", "(first sum)",
               "(rest sum)", "(cons '* (rest sum))", "(eval (cons '* (rest sum)))"))
    check("the tree from Go is a list",
          ["'((terrace and (not winter)) and since:2026-05)", "3", "'(terrace and (not winter))", "'and"],
          talk(folder, '(define tree (read (open-input-string "((terrace and (not winter)) and since:2026-05)")))',
               "tree", "(length tree)", "(first tree)", "(second tree)"))
    check("counters", ["1", "2", "1"],
          talk(folder, '(require "counter.rkt")', "(define mugs (make-counter))", "(define plates (make-counter))",
               "(mugs)", "(mugs)", "(plates)"))
    check("a tail call needs no stack", ['"done"', "50000005000000"],
          talk(folder, '(require "tail.rkt")', "(down 1000000)", "(total 10000000)"))
    deep = run(folder, sys.executable, "tail.py")
    check("Python gives up", (1, "RecursionError: maximum recursion depth exceeded"), (deep.returncode, deep.stderr.splitlines()[-1]))
    (folder / "old.txt").write_text("x", encoding="utf-8")
    check("read keeps the file, eval deletes it", ["'(delete-file \"old.txt\")", "#t", "#f"],
          talk(folder, '(define letter (read (open-input-string "(delete-file \\"old.txt\\")")))', "letter",
               '(file-exists? "old.txt")', "(eval letter)", '(file-exists? "old.txt")'))


def queries(folder):
    check("without winter", [BOARDS, ROOF], query(folder, "(and terrace (not winter))").stdout.splitlines())
    check("or", [GARDEN, ROOF], query(folder, "(and (or café beer) (not lyon))").stdout.splitlines())
    check("since", [ROOF], query(folder, "(and (and terrace (not winter)) (since 2026-06))").stdout.splitlines())
    check("ß and capital letters", query(folder, "strasse").stdout, query(folder, "Straße").stdout)
    check("ß is found", True, query(folder, "Straße").stdout != "")
    for text, message in (("(and terrace (xor winter river))", "match: no matching clause for '(xor winter river)"),
                          ("(and terrace", "string::1: read: expected a `)` to close `(`")):
        check(text, message, query(folder, text).stderr.splitlines()[0])
    check("saved.rkt", f"'(\"{BOARDS}\" \"{ROOF}\")\n'(\"{ROOF}\")\n", run(folder, "racket", "saved.rkt").stdout)


def macros(folder):
    repaired = (folder / "macros.rkt").read_text(encoding="utf-8")
    begin = '(require "macros.rkt" "counter.rkt")', "(define mugs (make-counter))"
    (folder / "macros.rkt").write_text(FAULTY, encoding="utf-8")
    check("the faulty macro runs the code twice",
          ["(+ 1 2) = 3", "3", "(mugs) = 1", "2", "'(begin (printf \"~s = ~s\\n\" '(mugs) (mugs)) (mugs))"],
          talk(folder, *begin, "(show (+ 1 2))", "(show (mugs))", "(syntax->datum (expand-once '(show (mugs))))"))
    (folder / "macros.rkt").write_text(repaired, encoding="utf-8")
    check("the repaired macro runs it once", ["(mugs) = 1", "1", "(mugs) = 2", "2"],
          talk(folder, *begin, "(show (mugs))", "(show (mugs))"))
    check("a function evaluates both", ["(+ 1 2) = 3", '"roof"', '"roof"'],
          talk(folder, *begin, "(define (either-function first second) (if first first second))",
               '(either-function "roof" (show (+ 1 2)))', '(either "roof" (show (+ 1 2)))'))
    check("hygiene", ['"roof"', "#f"],
          talk(folder, *begin, '(define found "roof")', "(either #f found)", "(let ([found #f]) (if found found found))"))
    check("the expansion of define-query", ["'(define (outside note) (matches? '(and terrace (not winter)) note))"],
          talk(folder, "(define-syntax-rule (define-query name tree) (define (name note) (matches? 'tree note)))",
               "(syntax->datum (expand-once '(define-query outside (and terrace (not winter)))))"))
    check("a function cannot define a name", "outside: undefined;",
          talk(folder, "(define (save name tree) (lambda (note) (matches? tree note)))",
               "(save outside (and terrace (not winter)))")[0].lstrip("; "))


def other_languages(folder):
    tree = ast.dump(ast.parse("terrace and not winter", mode="eval").body)
    check("Python's own tree", True, tree.startswith("BoolOp(op=And(), values=[Name(id='terrace'"))
    check("Python shows an expression", "1 + 2 = 3", f"{1 + 2 = }")
    if shutil.which("rustc") is None:
        print("left out: rustc is missing")
        return
    check("show.rs compiles", "", run(folder, "rustc", "--edition", "2024", "show.rs").stderr)
    check("show.rs", "1 + 2 = 3\nsum = 30\n", run(folder, str(folder / "show")).stdout)


if shutil.which("racket") is None:
    print("This test needs Racket.")
    sys.exit(77)
with tempfile.TemporaryDirectory() as temporary:
    folder = Path(temporary) / "racket"
    shutil.copytree(HERE, folder, ignore=shutil.ignore_patterns("__pycache__", "compiled"))
    shutil.copytree(COLLECTION, Path(temporary) / "aimee" / "collection")
    conversation(folder)
    queries(folder)
    macros(folder)
    other_languages(folder)
print("Failed:", ", ".join(failures) if failures else "nothing")
sys.exit(1 if failures else 0)
