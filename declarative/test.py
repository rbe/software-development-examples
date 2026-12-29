"""Start with `swipl related.pl`, `sqlite3 :memory: ".read related.sql"` and `python3 related.py`"""
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
failures = []


def check(name, expected, found):
    print("ok     " if expected == found else "FAILED ", name)
    if expected != found:
        print("  expected:", expected)
        print("  found:   ", found)
        failures.append(name)


def run(folder, *command):
    return subprocess.run(command, cwd=folder, capture_output=True, encoding="utf-8", timeout=120, stdin=subprocess.DEVNULL)


def answers(folder, file, question):
    # All values of X, in the order in which Prolog finds them.
    goal = f"forall(({question}), (write(X), nl))"
    return run(folder, "swipl", "-g", goal, "-t", "halt", file).stdout.split()


def sql(folder, *commands):
    return run(folder, "sqlite3", ":memory:", ".read related.sql", *commands)


def one_task_three_languages(folder):
    pairs = ["books|flowers", "hall_paint|heating", "heating|main_valve", "library_card|roof_cafe",
             "roof_cafe|terrace_boards", "roof_cafe|winter_terrace", "terrace_boards|winter_terrace"]
    check("SQL: seven pairs", pairs, sql(folder).stdout.splitlines())
    check("Python: the same pairs", pairs, run(folder, sys.executable, "related.py").stdout.splitlines())
    found = answers(folder, "related.pl", "related(A, B), X = A/B")
    check("Prolog: 16 answers", 16, len(found))
    check("Prolog: the same pairs", pairs, sorted({"|".join(pair.split("/")) for pair in found if pair.split("/")[0] < pair.split("/")[1]}))


def sql_section(folder):
    check("terrace", ["winter_terrace", "terrace_boards", "roof_cafe"],
          sql(folder, "SELECT note FROM mentions WHERE topic = 'terrace';").stdout.splitlines()[7:])
    check("a misspelled value: nothing", [], sql(folder, "SELECT note FROM mentions WHERE topic = 'terace';").stdout.splitlines()[7:])
    check("a misspelled column: an error", True, "no such column: topc" in sql(folder, "SELECT note FROM mentions WHERE topc = 'terrace';").stderr)
    result = run(folder, "sqlite3", ":memory:", ".read slow.sql").stdout
    check("slow.sql: the plans", ["SEARCH b USING AUTOMATIC COVERING INDEX (topic=?)", "SCAN b", "SEARCH b USING INDEX by_topic (<expr>=?)"],
          re.findall(r"`--(.+)", result))
    check("slow.sql: one answer", ["10000"] * 3, re.findall(r"^\d+$", result, re.M))
    first, second, third = [float(time) for time in re.findall(r"real (\d+\.\d+)", result)]
    check("slow.sql: without an index much slower", True, second > 20 * first and second > 20 * third)


def prolog_section(folder):
    check("topics of heating", ["valve", "cellar", "paint"], answers(folder, "related.pl", "mentions(heating, X)"))
    check("notes with valve", ["heating", "main_valve"], answers(folder, "related.pl", "mentions(X, valve)"))
    check("related to heating", ["main_valve", "hall_paint", "hall_paint"], answers(folder, "related.pl", "related(heating, X)"))
    check("unification", ["heating/valve"], answers(folder, "related.pl", "mentions(heating, T) = mentions(N, valve), X = N/T"))
    check("no unification", [], answers(folder, "related.pl", "mentions(heating, X) = mentions(flowers, X)"))
    check("a misspelled fact: nothing", [], answers(folder, "related.pl", "related(heatin, X)"))
    text = (folder / "related.pl").read_text(encoding="utf-8")
    moved = text.replace("    mentions(A, Topic),\n    mentions(B, Topic),\n    A \\= B.", "    A \\= B,\n    mentions(A, Topic),\n    mentions(B, Topic).")
    (folder / "moved.pl").write_text(moved, encoding="utf-8")
    check("inequality first: nothing", (True, []), (moved != text, answers(folder, "moved.pl", "related(heating, X)")))
    check("connected.pl ends at the limit", True, "Stack limit" in run(folder, "swipl", "-g", "connected(main_valve, _)", "-t", "halt", "connected.pl").stderr)
    check("connected_table.pl", ["hall_paint", "heating", "main_valve"], sorted(answers(folder, "connected_table.pl", "connected(main_valve, X)")))
    check("from the library card", ["library_card", "roof_cafe", "terrace_boards", "winter_terrace"],
          sorted(answers(folder, "connected_table.pl", "connected(library_card, X)")))


def exercise(folder):
    def rules(question):
        return answers(folder, "rules.pl", question)
    check("beer garden", ["bank"], rules("related(beer_garden, X)"))
    check("wine bar", ["beer_garden", "winter_terrace", "terrace_boards", "roof_cafe"], rules("related(wine_bar, X)"))
    check("winter terrace", ["terrace_boards", "roof_cafe", "beer_garden", "wine_bar"], rules("related(winter_terrace, X)"))
    check("bank", ([], ["beer_garden"]), (rules("related(bank, X)"), rules("together(bank, X)")))
    check("together: beer garden", ["bank", "winter_terrace", "terrace_boards", "roof_cafe", "wine_bar"], rules("together(beer_garden, X)"))
    text = (folder / "rules.pl").read_text(encoding="utf-8")
    (folder / "advice.pl").write_text(text.replace("offers(bank, cash)", "offers(bank, advice)"), encoding="utf-8")
    check("counter-check: without cash no bank", [], answers(folder, "advice.pl", "related(beer_garden, X)"))
    rows = sql(folder, "CREATE TABLE kind_of (topic TEXT, wider TEXT);",
               "INSERT INTO kind_of VALUES ('terrace', 'outside'), ('yard', 'outside');",
               "INSERT INTO mentions VALUES ('beer_garden', 'outside'), ('wine_bar', 'yard');",
               "SELECT a.note, b.note FROM mentions AS a JOIN kind_of AS k ON a.topic = k.topic JOIN mentions AS b ON b.topic = k.wider;")
    check("the second rule in SQL", [f"{note}|beer_garden" for note in ("roof_cafe", "terrace_boards", "wine_bar", "winter_terrace")],
          sorted(rows.stdout.splitlines()[7:]))
    check("heating is as before", ["main_valve", "hall_paint", "hall_paint"], rules("related(heating, X)"))


for tool in ("swipl", "sqlite3"):
    if not shutil.which(tool):
        print("skipped:", tool, "is missing")
        sys.exit(77)
with tempfile.TemporaryDirectory() as temporary:
    copy = Path(temporary).resolve() / "code"
    shutil.copytree(HERE, copy)
    one_task_three_languages(copy)
    sql_section(copy)
    prolog_section(copy)
    exercise(copy)
sys.exit(f"{len(failures)} failed" if failures else 0)
