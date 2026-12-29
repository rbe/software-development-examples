"""With the folder `collection` in `../aimee`: `runghc Check.hs`, `runghc RankCheck.hs` and `runghc Search.hs`; then `ghc Fold.hs` and `./Fold +RTS -s`. Needs GHC and QuickCheck"""
import os
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
# The invented notes: beside this folder in the examples repository, three levels up in the book.
COLLECTION = next(HERE / up / "collection" for up in ("..", "../../..") if (HERE / up / "collection").is_dir())
BOARDS, WINTER = "2026-05-23-terrace-boards.txt", "2026-01-25-winter-terrace.txt"
PASSED = "+++ OK, passed 100 tests."
failures = []


def check(name, expected, found):
    if expected != found:
        failures.append(name)
    print("ok    " if expected == found else "FAILED", name)
    if expected != found:
        print(f"  expected: {expected!r}\n  found:    {found!r}")


def run(folder, *command, text=None):
    return subprocess.run(command, cwd=folder, input=text, capture_output=True, encoding="utf-8", timeout=300,
                          env={**os.environ, "LC_ALL": "C.UTF-8"})


def talk(folder, *lines):
    """Types the lines into GHCi and returns what it answers, without the prompts."""
    result = run(folder, "ghci", "-ignore-dot-ghci", "-v0", text="\n".join(lines) + "\n")
    return [line for line in (result.stdout + result.stderr).splitlines() if line]


def change(folder, name, old, new):
    text = (folder / name).read_text(encoding="utf-8")
    assert text.count(old) == 1, (name, old)
    (folder / name).write_text(text.replace(old, new), encoding="utf-8")


def conversations(folder):
    check("an equation", ["[0,0,0]"], talk(folder, "numbers = [1, 2, 3]", "numbers = 0 : numbers", "take 3 numbers"))
    check("total", ["50"], talk(folder, "total [] = 0; total (x : rest) = x + total rest", "total [30, 12, 8]"))
    check("types of effects", ["reverse :: [a] -> [a]", "getLine :: IO String", "readFile :: FilePath -> IO String"],
          talk(folder, ":type reverse", ":type getLine", ":type readFile"))
    refused = " ".join(talk(folder, '"Hello " ++ getLine'))
    check("an action is no string", True, "GHC-83865" in refused and "IO String" in refused)
    squares = "squares = map (^ 2) [1 ..] :: [Int]"
    check("laziness", ["squares = _", "[1,4,9,16,25]", "squares = 1 : 4 : 9 : 16 : 25 : _", "[1,4,9,16,25,36,49]",
                       "squares = 1 : 4 : 9 : 16 : 25 : 36 : 49 : 64 : _"],
          talk(folder, squares, ":sprint squares", "take 5 squares", ":sprint squares", "takeWhile (< 50) squares", ":sprint squares"))
    check("part B", ["[1,4,9]", "7", "[1024]", "[49,196,441]"],
          talk(folder, squares, "take 3 (filter (< 10) squares)", "length (take 7 squares)", "take 1 (filter (> 1000) squares)",
               "take 3 (filter (\\n -> n `mod` 7 == 0) squares)"))
    check("types", ["swap :: (b, a) -> (a, b)", "count :: Eq a => a -> [a] -> Int", "second :: (a, b) -> b",
                    "twice :: (t -> t) -> t -> t", "both :: (t -> b) -> (t, t) -> (b, b)", "choose :: p -> p -> Bool -> p",
                    "among :: Eq a => a -> [a] -> Bool"],
          talk(folder, "swap (x, y) = (y, x)", ":type swap", "count wanted found = length (filter (== wanted) found)", ":type count",
               "second (x, y) = y", ":type second", "twice f x = f (f x)", ":type twice", "both f (x, y) = (f x, f y)", ":type both",
               "choose yes no answer = if answer then yes else no", ":type choose",
               "among wanted found = length (filter (== wanted) found) > 0", ":type among"))
    check("monads", ['Just "Mill Street"', 'Just "Old Mill"', "Nothing", "[1,10,2,20,3,30]"],
          talk(folder, 'streets = [("Emil", "Mill Street"), ("Jana", "Harbor Road")]', 'stops = [("Mill Street", "Old Mill")]',
               'lookup "Emil" streets', 'lookup "Emil" streets >>= \\street -> lookup street stops',
               'lookup "Jana" streets >>= \\street -> lookup street stops', "[1, 2, 3] >>= \\n -> [n, n * 10]"))
    check("currying", ['matches (Word "roof") :: Note -> Bool'], talk(folder, ":load Query.hs", ':type matches (Word "roof")'))


def queries(folder):
    collection = [":load Search.hs", 'notes <- readNotes "../aimee/collection"',
                  'query = And (Word "terrace") (Not (Since "2026-06"))', "label query",
                  "search (simplify query) notes == search query notes",
                  'lease = ("lease.txt", Note Nothing ["terrace"])', "search (simplify query) [lease] == search query [lease]"]
    check("Search.hs", [WINTER, BOARDS], run(folder, "runghc", "Search.hs").stdout.splitlines())
    check("the right rules", ['"(terrace and (not since:2026-06))"', "True", "True"], talk(folder, *collection))
    check("the property holds", PASSED, run(folder, "runghc", "Check.hs").stdout.strip())
    change(folder, "Query.hs", "simplify (Not inner) =",
           "simplify (Not (Since day)) = Before day\nsimplify (Not (Before day)) = Since day\nsimplify (Not inner) =")
    check("the wrong rules pass on the collection only", ['"(terrace and (not since:2026-06))"', "True", "False"], talk(folder, *collection))
    found = run(folder, "runghc", "Check.hs").stdout
    check("a counterexample without a date", True,
          re.search(r'Falsified.*\nNot \((Since|Before) "[\d-]+"\)\nNote \{date = Nothing, wordsOf = \[\]\}', found) is not None)
    change(folder, "Check.hs", "oneof [return Nothing, Just <$> day]", "(Just <$> day)")
    check("a generator with dates only sees nothing", PASSED, run(folder, "runghc", "Check.hs").stdout.strip())
    change(folder, "Query.hs", "matches (Not inner) note = not (matches inner note)\n", "")
    warning = run(folder, "ghc", "-Wall", "-c", "Query.hs").stderr
    check("a missing case", True, "non-exhaustive" in warning and "(Not _) _" in warning)


def ranking(folder):
    example = 'rank ["roof"] [("bins", ["bins"]), ("cafe", ["roof", "terrace"])]'
    check("rank", ['["cafe","bins"]'], talk(folder, ":load Rank.hs", example))
    check("the repaired ranking", PASSED, run(folder, "runghc", "RankCheck.hs").stdout.strip())
    text = (folder / "Rank.hs").read_text(encoding="utf-8")
    text = text[:text.index("rank wanted notes")] + "rank wanted = map fst . sortOn (negate . score wanted . snd)\n"
    (folder / "Rank.hs").write_text(text, encoding="utf-8")
    check("the faulty rank", ['["cafe","bins"]'], talk(folder, ":load Rank.hs", example))
    check("equal scores", True, "Falsified" in run(folder, "runghc", "RankCheck.hs").stdout)


def memory(folder):
    used = {}
    for name in ("Fold", "Strict"):
        run(folder, "ghc", "-v0", f"{name}.hs")
        result = run(folder, str(folder / name), "+RTS", "-s")
        check(name, "50000005000000", result.stdout.strip())
        used[name] = int(re.search(r"(\d+) MiB total memory", result.stderr)[1])
    check("the lazy sum needs far more memory", True, used["Fold"] > 20 * used["Strict"])


if sys.platform != "linux":
    print("This test was written for Linux: elsewhere, GHC and QuickCheck are installed in another way.")
    sys.exit(77)
if shutil.which("ghc") is None or run(HERE, "ghc-pkg", "latest", "QuickCheck").returncode != 0:
    print("This test needs GHC and QuickCheck.")
    sys.exit(77)
with tempfile.TemporaryDirectory() as temporary:
    folder = Path(temporary) / "haskell"
    shutil.copytree(HERE, folder, ignore=shutil.ignore_patterns("__pycache__"))
    shutil.copytree(COLLECTION, Path(temporary) / "aimee" / "collection")
    conversations(folder)
    queries(folder)
    ranking(folder)
    memory(folder)
print("Failed:", ", ".join(failures) if failures else "nothing")
sys.exit(1 if failures else 0)
