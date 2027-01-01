"""`cc splitter/split.c -o splitter/split-c` and then `./splitter/split-c < NOTE`; `rustc --edition 2024 splitter/split.rs -o splitter/split` and then `./splitter/split < NOTE`; `python3 words.py < NOTE`; `cc NAME.c -o NAME` and then `./NAME`, better with `-g -fsanitize=address,undefined`; `rustc --edition 2024 NAME.rs`, which refuses the faulty ones; `go run NAME.go`; `python3 aimee.py` as in the last chapter"""
import os
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
# The invented notes: beside this folder in the examples repository, three levels up in the book.
COLLECTION = next(HERE / up / "collection" for up in ("..", "../../..") if (HERE / up / "collection").is_dir())
# What differs between the systems: beside this folder in the examples repository, in tools/examples in the book.
sys.path.append(str(next(HERE / up for up in ("..", "../../../tools/examples") if (HERE / up / "systems.py").is_file())))
import systems
LONG = "Kraftfahrzeughaftpflichtversicherung"
CHECKED = ("-g", "-fsanitize=address,undefined")
failures = []


def check(name, expected, found):
    if expected != found:
        failures.append(name)
    print("ok    " if expected == found else "FAILED", name)
    if expected != found:
        print(f"  expected: {expected!r}\n  found:    {found!r}")


def run(folder, *command, typed=""):
    return subprocess.run(systems.command(folder, command), cwd=folder, input=typed, capture_output=True, encoding="utf-8", errors="replace",
                          timeout=120,
                          env={**os.environ, "PYTHONUTF8": "1", "ASAN_OPTIONS": "detect_stack_use_after_return=1"})


def build_c(folder, source, target, *options):
    subprocess.run(["cc", *options, source, "-o", target], cwd=folder, check=True, stderr=subprocess.DEVNULL)


def rust(folder, name):
    return run(folder, "rustc", "--edition", "2024", f"{name}.rs", "-o", name + (".exe" if systems.WINDOWS else ""))


def faulty_c(folder):
    # Only what the checking tools report is certain. A plain run of a faulty program promises nothing.
    for name, words, report in (("neighbor", ("electrocardiogram",), "index 16 out of bounds"),
                                ("late", (), "heap-use-after-free"), ("twice", (), "double-free"), ("grow", (), "heap-use-after-free"),
                                ("gone", (), "stack-use-after-return"), ("puzzle_a", (), "index 3 out of bounds"),
                                ("puzzle_b", (), "double-free"), ("puzzle_c", (), "heap-use-after-free")):
        build_c(folder, f"{name}.c", name + "-check", *CHECKED)
        check(f"{name}.c: {report}", True, report in run(folder, f"./{name}-check", *words).stderr)
    result = run(folder, "./neighbor-check", "telescope")
    check("neighbor.c: a short word gives no report", ("telescope: 3 times\n", ""), (result.stdout, result.stderr))
    for name in ("pointer", "where"):
        build_c(folder, f"{name}.c", name, *CHECKED)
        result = run(folder, f"./{name}")
        check(f"{name}.c is correct", (0, ""), (result.returncode, result.stderr))
    check("pointer.c", "Now it is 70", run(folder, "./pointer").stdout.splitlines()[1])


def rust_answers(folder):
    for name, code in (("late", "E0382"), ("twice", "E0382"), ("grow", "E0502"), ("gone", "E0106"), ("first_word", "E0597"),
                       ("puzzle_b", "E0382"), ("puzzle_c", "E0382")):
        result = rust(folder, name)
        check(f"{name}.rs is refused with {code}", (True, True), (result.returncode != 0, f"error[{code}]" in result.stderr))
    for name, words, length in (("neighbor", ("electrocardiogram",), 16), ("puzzle_a", (), 3)):
        check(f"{name}.rs is built", 0, rust(folder, name).returncode)
        result = run(folder, f"./{name}", *words)
        check(f"{name}.rs stops", (101, True),
              (result.returncode, f"index out of bounds: the len is {length} but the index is {length}" in result.stderr))
    check("neighbor.rs: a short word", "telescope: 3 times\n", run(folder, "./neighbor", "telescope").stdout)
    rust(folder, "borrow")
    check("borrow.rs", '2 drinks: ["tea", "milk"]\n', run(folder, "./borrow").stdout)
    check("trust.rs is built", 0, rust(folder, "trust").returncode)


def go_answers(folder):
    check("share.go", "35 240 [coffee water] [coffee water]\n", run(folder, "go", "run", "share.go").stdout)
    check("gone.go", "Best price: 19\n", run(folder, "go", "run", "gone.go").stdout)
    sizes = [line.split()[-2] for line in run(folder, "go", "run", "forget.go").stdout.splitlines()]
    check("forget.go", ["0", "100", "100", "0"], sizes)


def splitter(folder):
    def out(program, text):
        return run(folder, f"./splitter/{program}", typed=text)

    notes = "".join(path.read_text(encoding="utf-8") for path in sorted(COLLECTION.iterdir()) if path.suffix in (".txt", ".md"))
    build_c(folder, "splitter/split.c", "splitter/split-c", *CHECKED)
    build_c(folder, "splitter/split_fixed.c", "splitter/split-fixed", *CHECKED)
    check("split.rs is built", 0, rust(folder, "splitter/split").returncode)

    old = out("split-c", notes)
    check("split.c: the collection gives no report", (0, ""), (old.returncode, old.stderr))
    check("split_fixed.c: the same words", old.stdout, out("split-fixed", notes).stdout)
    for length in (15, 16, 17, 31, 32, 33):
        word = "x" * length
        check(f"split.c: a word of {length} letters is reported", length > 15, out("split-c", f"the {word} ends\n").stderr != "")
        result = out("split-fixed", f"the {word} ends\n")
        check("  and not with split_fixed.c", (["the", word, "ends"], ""), (result.stdout.splitlines(), result.stderr))

    words = run(folder, sys.executable, "words.py", typed=notes).stdout
    check("split.rs: the same 747 words as text.py", (747, words), (len(words.splitlines()), out("split", notes).stdout))
    check("split.rs: the long word", ["pay", "the", LONG.lower(), "by", "friday"],
          out("split", f"Pay the {LONG} by Friday.\n").stdout.splitlines())
    accent = "cafe\u0301\n"
    check("split.rs loses a separate accent, text.py does not", ("cafe\n", "café\n"),
          (out("split", accent).stdout, run(folder, sys.executable, "words.py", typed=accent).stdout))


def start_files(folder):
    # What the reader completes in the exercise must be built before and after
    for name, printed in (("a", "Sum of 3 prices: 0"), ("b", "Second price: 240"), ("c", "Total: 275")):
        check(f"start_{name}.rs is built", 0, rust(folder, f"start_{name}").returncode)
        check(f"start_{name}.rs", printed, run(folder, f"./start_{name}").stdout.strip())
    options = ("-g", "-fsanitize=address,undefined")
    build_c(folder, "splitter/split_start.c", "splitter/split-start", *options)
    result = run(folder, "./splitter/split-start", typed="x" * 16 + "\n")
    check("split_start.c: a word of 16 letters is reported", True, "heap-buffer-overflow" in result.stderr)


for tool in systems.TOOLS:
    if not shutil.which(tool):
        print("skipped:", tool, "is missing")
        sys.exit(77)
with tempfile.TemporaryDirectory() as temporary:
    copy = Path(temporary).resolve() / "code"
    shutil.copytree(HERE, copy)
    rust_answers(copy)
    go_answers(copy)
    if systems.WINDOWS:
        print("left out: the programs in C, because for them the chapter goes to Linux, under WSL")
    else:
        faulty_c(copy)
        splitter(copy)
        start_files(copy)
sys.exit(f"{len(failures)} failed" if failures else 0)
