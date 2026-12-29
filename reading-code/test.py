"""`python3 pieces.py "LINE"`; `python3 shipping.py`; `go run shipping.go`; `rustc --edition 2024 shipping.rs` and then `./shipping`; `go run allowed.go`. Only to read, but complete: `shipping.js`, `shipping.c`, `shipping.rkt`, `shipping.hs`, `late.hs`, `bill.rkt`"""
import os
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
EXE = ".exe" if os.name == "nt" else ""
failures = []


def check(name, expected, found):
    if expected != found:
        failures.append(name)
    print("ok    " if expected == found else "FAILED", name)
    if expected != found:
        print(f"  expected: {expected!r}\n  found:    {found!r}")


def run(folder, *command):
    return subprocess.run(command, cwd=folder, capture_output=True, encoding="utf-8", timeout=120,
                          env={**os.environ, "PYTHONUTF8": "1", "NO_COLOR": "1"})


def lines(folder, *command):
    return run(folder, *command).stdout.splitlines()


def pieces(folder, line):
    return lines(folder, sys.executable, "pieces.py", line)


def built(folder, name, *command):
    result = run(folder, *command)
    return lines(folder, str(folder / (name + EXE))) if result.returncode == 0 else [result.stderr]


def python(folder):
    check("pieces of the line with if", ["KEYWORD  if", "NAME     total", "OP       >", "NUMBER   50", "OP       :", "NAME     cost", "OP       =",
                                         "NUMBER   0", "COMMENT  # free"], pieces(folder, "if total>50: cost = 0  # free"))
    check("spaces make no difference", pieces(folder, "cost = cost + 8"), pieces(folder, "cost=cost+8"))
    check("part A", [5, 6, 9], [len(pieces(folder, line)) for line in
                                ("cost=cost+8", "return price * 2 >= limit", "print(shipping(50, False))")])
    for text, value in (("7 - 3 - 2", "2"), ("2 ** 3 ** 2", "512"), ("-3 ** 2", "-9"), ("3 > 2 > 1", "True"), ("10 - 4 / 2", "8.0"),
                        ("not 3 > 2 and 1 > 2", "False"), ("(not (3 > 2)) and (1 > 2)", "False"), ("1 < 5 < 3", "False"), ("7 / 2", "3.5")):
        check(text, [value], lines(folder, sys.executable, "-c", f"print({text})"))
    check("shipping.py", ["5"], lines(folder, sys.executable, "shipping.py"))


def go(folder):
    check("shipping.go", ["5"], lines(folder, "go", "run", "shipping.go"))
    check("allowed.go", ["free instead of 5"], lines(folder, "go", "run", "allowed.go"))

    def errors(name, body):
        (folder / name).write_text('package main\n\nimport "fmt"\n\nfunc main() {\n\ttotal, i := 60, 0\n\t' + body + "\n\tfmt.Println(total, i)\n}\n", encoding="utf-8")
        return run(folder, "go", "run", name).stderr

    check("an if without brackets", True, "expected {" in errors("bare.go", 'if total > 50 fmt.Println("free")'))
    for number, loop, allowed in ((1, "for {\n\t\tbreak\n\t}", True), (2, "for ; i < 3; i++ {\n\t}", True),
                                  (3, "for i < 5; {\n\t\ti++\n\t}", False), (4, "for i := 0; i < 2; {\n\t\ti++\n\t}", True)):
        check(f"part D, {number}", allowed, errors(f"loop{number}.go", loop) == "")
    check("3 > 2 > 1 is refused", True, "invalid operation" in errors("chain.go", "fmt.Println(3 > 2 > 1)"))
    check("7 / 2 in Go", ["3 60 0"], [run(folder, "go", "run", _write(folder, "half.go",
          'package main\n\nimport "fmt"\n\nfunc main() {\n\tfmt.Println(7/2, 60, 0)\n}\n')).stdout.strip()])


def _write(folder, name, text):
    (folder / name).write_text(text, encoding="utf-8")
    return name


def rust(folder):
    check("shipping.rs", ["5"], built(folder, "shipping", "rustc", "--edition", "2024", "shipping.rs"))
    _write(folder, "chain.rs", 'fn main() {\n    println!("{}", 3 > 2 > 1);\n}\n')
    check("3 > 2 > 1 in Rust", True, "cannot be chained" in run(folder, "rustc", "--edition", "2024", "chain.rs").stderr)


def others(folder):
    """The languages that are only read. What is not installed is left out."""
    def there(tool, what):
        if shutil.which(tool):
            return True
        print("left out:", what, "because", tool, "is missing")
        return False

    if there("cc", "shipping.c"):
        check("shipping.c", ["5"], built(folder, "shipping-c", "cc", "shipping.c", "-o", "shipping-c"))
    if there("gcc", "3 > 2 > 1 in C") and sys.platform == "linux":
        _write(folder, "chain.c", '#include <stdio.h>\nint main(void) { printf("%d\\n", 3 > 2 > 1); }\n')
        check("3 > 2 > 1 in C", ["0"], built(folder, "chain-c", "gcc", "chain.c", "-o", "chain-c"))
    if there("node", "shipping.js"):
        check("shipping.js", ["5"], lines(folder, "node", "shipping.js"))
        check("JavaScript", ["false 3.5 true"], lines(folder, "node", "-e", "console.log(3 > 2 > 1, 7 / 2, 0 < 50 < 10)"))
    if there("racket", "shipping.rkt and bill.rkt"):
        check("Racket", [["5"], ["22"]], [lines(folder, "racket", "shipping.rkt"), lines(folder, "racket", "bill.rkt")])
    if there("ghc", "shipping.hs and late.hs"):
        for name, expected in (("shipping", ["5"]), ("late", ["drill", "tent"])):
            check(f"{name}.hs", expected, built(folder, name + "-hs", "ghc", "-v0", name + ".hs", "-o", name + "-hs"))


for tool in ("go", "rustc"):
    if not shutil.which(tool):
        print("skipped:", tool, "is missing")
        sys.exit(77)
with tempfile.TemporaryDirectory() as temporary:
    copy = Path(temporary).resolve() / "code"
    shutil.copytree(HERE, copy)
    python(copy)
    go(copy)
    rust(copy)
    others(copy)
sys.exit(f"{len(failures)} failed" if failures else 0)
