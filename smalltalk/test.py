"""With Pharo 14 in the folder `~/pharo` as in the chapter: `vm/pharo --headless Pharo.image st start.st --save --quit`, then `vm/pharo --headless Pharo.image test Aimee`"""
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
PHARO = Path(os.environ.get("PHARO", Path.home() / "pharo"))
# The virtual machine has another name on each system.
VM = {"darwin": "vm/Pharo.app/Contents/MacOS/Pharo", "win32": "vm/PharoConsole.exe"}.get(sys.platform, "vm/pharo")
if not (PHARO / "Pharo.image").is_file() or not (PHARO / VM).is_file():
    print(f"Pharo 14 is missing: no Pharo.image and {VM} in {PHARO}. Another folder: PHARO=FOLDER python3 test.py")
    sys.exit(77)
failures = []

# The first versions of two methods, which the chapter improves step by step.
FIRST_RELATED = """relatedTo: aNote

	^ notes select: [ :each |
		each ~= aNote and: [ (self wordsIn: each and: aNote) isNotEmpty ] ]"""
FIRST_WORDS = """wordsIn: aNote and: anotherNote

	^ aNote words intersection: anotherNote words"""
FIRST_CONTEST = [("initialize", "	super initialize.\n	weights := OrderedCollection new"),
                 ("add: aText", "	weights add: (Number readFrom: aText)"),
                 ("size", "	^ weights size"),
                 ("summary", "	^ weights size printString , ' pumpkins'")]


def check(name, expected, found):
    if expected != found:
        failures.append(name)
    print("ok    " if expected == found else "FAILED", name)
    if expected != found:
        print(f"  expected: {expected!r}\n  found:    {found!r}")


def pharo(folder, *arguments):
    result = subprocess.run([folder / VM, "--headless", "Pharo.image", *arguments], cwd=folder,
                            capture_output=True, encoding="utf-8", timeout=300)
    return (result.stdout + result.stderr).replace("\r", "\n")


def evaluate(folder, code, save=False):
    return pharo(folder, "eval", *(["--save"] if save else []), code).strip()


def quoted(text):
    return "'" + text.replace("'", "''") + "'"


def method(name, class_name):
    """The source of one method in the Tonel file, as the browser shows it."""
    text = (HERE / "src" / "Aimee" / f"{class_name}.class.st").read_text(encoding="utf-8")
    head, body = re.search(rf"^{class_name} >> ({re.escape(name)}.*?) \[\n(.*?)\n\]$", text, re.M | re.S).groups()
    return f"{head}\n{body}"


def compile_method(folder, class_name, source):
    evaluate(folder, f"{class_name} compile: {quoted(source)}", save=True)


def tests(folder):
    """The last line of the test runner, and what every red test reports first."""
    output = pharo(folder, "test", "--no-xterm", "Aimee")
    red = re.findall(r"^\[(?:FAIL|ERROR)\] +ShelfTest>>#(\w+)\n(.+)", output, re.M)
    return re.search(r"^\d+ run, .*", output, re.M)[0], red


def messages(folder):
    for code, expected in [
            ("3 + 4", "7"), ("3 + 4 * 10", "70"), ("3 + (4 * 10)", "43"), ("7 class", "SmallInteger"),
            ("100 factorial class", "LargePositiveInteger"), ("nil class", "UndefinedObject"),
            ("(3 < 4) ifTrue: [ 'yes' ] ifFalse: [ 'no' ]", "'yes'"), ("7 respondsTo: #relatedTo:", "false"),
            ("3 perform: #+ with: 4", "7"), ("(3/4) + (1/4)", "1")]:
        check(code, expected, evaluate(folder, code))
    check("unknown message", True, "Instance of SmallInteger did not understand #applaud" in evaluate(folder, "7 applaud"))


def image(folder):
    evaluate(folder, "Smalltalk at: #Guests put: 41", save=True)
    check("a value in the image", "42", evaluate(folder, "(Smalltalk at: #Guests) + 1"))
    evaluate(folder, "Smalltalk at: #Guests put: 1000")
    check("without --save it is lost", "41", evaluate(folder, "Smalltalk at: #Guests"))


def contest(folder, finished):
    evaluate(folder, "(Object << #Contest slots: { #weights }; package: 'Contest') install", save=True)
    for head, body in FIRST_CONTEST:
        compile_method(folder, "Contest", f"{head}\n\n{body}")
    found = evaluate(folder, "(Contest >> #add:) symbolic asString")
    check("bytecode", ["pushRcvr: 0", "pushLit: Number", "pushTemp: 0", "send: readFrom:", "send: add:", "pop", "returnSelf"],
          re.findall(r"<\w\w> (.*)", found.replace("'", "")) or found)
    check("a pumpkin over 150", True, "Reading a number failed: a digit between 0 and 9 expected"
          in evaluate(folder, "Contest new add: 'over 150'"))
    source = (HERE / "src" / "Contest" / "Contest.class.st").read_text(encoding="utf-8")
    body = re.search(r"^Contest >> summary \[\n(.*?)\n\]$", source, re.M | re.S)[1]
    live = f"""| contest ticker |
contest := Contest new.
contest add: '87.5'.
ticker := [ [ Transcript show: contest summary; cr. 200 milliSeconds wait ] repeat ] fork.
500 milliSeconds wait.
Contest compile: {quoted("summary" + chr(10) + body)}.
500 milliSeconds wait.
ticker terminate"""
    lines = [line for line in evaluate(folder, live).splitlines() if "pumpkins" in line]
    check("changed while it runs", ("1 pumpkins", "1 pumpkins, heaviest 87.5 kg"), (lines[0], lines[-1]))
    check("the repaired contest", "'2 pumpkins, heaviest 150 kg'",
          evaluate(finished, "Contest new add: 'over 150'; add: '112.5'; summary"))


def load(folder, package):
    evaluate(folder, f"(TonelReader on: {quoted(str(HERE / 'src'))} asFileReference fileName: '{package}') version load", save=True)


def test_first(folder):
    pharo(folder, "st", str(HERE / "start.st"), "--save", "--quit")
    compile_method(folder, "ShelfTest", method("testFindsSharedWord", "ShelfTest"))
    check("step 1, red", ("1 run, 0 passes, 0 failures, 1 errors.",
                          [("testFindsSharedWord", "Instance of Shelf did not understand #relatedTo:")]), tests(folder))
    compile_method(folder, "Shelf", FIRST_RELATED)
    compile_method(folder, "Shelf", FIRST_WORDS)
    check("step 1, green", ("1 run, 1 passes, 0 failures, 0 errors.", []), tests(folder))
    compile_method(folder, "ShelfTest", method("testMostSharedWordsFirst", "ShelfTest"))
    check("step 2, red", ("2 run, 1 passes, 1 failures, 0 errors.",
                          [("testMostSharedWordsFirst",
                            "TestFailure: Got an Array(paint valve) instead of an Array(valve paint).")]), tests(folder))
    compile_method(folder, "Shelf", method("relatedTo:", "Shelf"))
    check("step 2, green", ("2 run, 2 passes, 0 failures, 0 errors.", []), tests(folder))
    check("without step 3, 34 notes are related to the heating", 34, len(related(folder, "2026-01-06-heating.txt")))
    compile_method(folder, "ShelfTest", method("testCommonWordsDoNotCount", "ShelfTest"))
    check("step 3, red", ("3 run, 2 passes, 1 failures, 0 errors.", [("testCommonWordsDoNotCount", "TestFailure: Assertion failed")]),
          tests(folder))
    compile_method(folder, "Shelf", method("isCommon:", "Shelf"))
    compile_method(folder, "Shelf", method("wordsIn: aNote and:", "Shelf"))
    check("step 3, green", ("3 run, 3 passes, 0 failures, 0 errors.", []), tests(folder))
    compile_method(folder, "ShelfTest", method("testFindsLoners", "ShelfTest"))
    check("exercise, red", ("4 run, 3 passes, 0 failures, 1 errors.",
                            [("testFindsLoners", "Instance of Shelf did not understand #loners")]), tests(folder))
    compile_method(folder, "Shelf", method("loners", "Shelf"))
    check("exercise, green", ("4 run, 4 passes, 0 failures, 0 errors.", []), tests(folder))


def shelf(folder, code):
    result = evaluate(folder, f"| shelf | shelf := Shelf new. shelf readFolder: {quoted(str(COLLECTION))} asFileReference. {code}")
    return re.findall(r"[-\w]+\.(?:txt|md)", result) or result


def related(folder, name):
    return shelf(folder, f"shelf relatedTo: (shelf noteNamed: '{name}')")


def collection(folder):
    check("related to the heating", ["2026-02-02-main-valve.txt", "2026-07-03-hall-paint.txt"],
          related(folder, "2026-01-06-heating.txt")[:2])
    check("related to the heating, in all", 7, len(related(folder, "2026-01-06-heating.txt")))
    check("related to the beer garden", "2026-03-09-passport.txt", related(folder, "2026-05-14-beer-garden.txt")[0])
    check("loners", ["2026-03-28-gruen.txt", "2026-05-09-strasse.txt"], shelf(folder, "shelf loners"))


def without_groups(text):
    return re.sub(r"^\{ #category : .*\n", "", text, flags=re.M).strip()


def git(folder):
    """What the window "Git Repositories Browser" does, without the window."""
    if not shutil.which("git"):
        print("left out: git is missing")
        return
    repository = folder / "aimee-pharo"
    (repository / "src").mkdir(parents=True)
    (repository / ".project").write_text("{\n\t'srcDirectory' : 'src'\n}\n")
    (repository / "src" / ".properties").write_text("{\n\t#format : #tonel\n}\n")
    for command in (["init", "-q"], ["config", "user.name", "you"], ["config", "user.email", "you@example.org"],
                    ["add", "."], ["commit", "-q", "-m", "Start"]):
        subprocess.run(["git", *command], cwd=repository, check=True)
    evaluate(folder, f"""| repo |
repo := IceRepositoryCreator new location: {quoted(str(repository))} asFileReference; createRepository.
repo register.
repo workingCopy addPackageNamed: 'Aimee'.
repo workingCopy commitWithMessage: 'Find related notes'""")
    files = subprocess.run(["git", "show", "--name-only", "--format=%s"], cwd=repository, capture_output=True, text=True)
    check("committed from the image", ["Find related notes", "", "src/Aimee/Note.class.st", "src/Aimee/Shelf.class.st",
                                       "src/Aimee/ShelfTest.class.st", "src/Aimee/package.st"], files.stdout.splitlines())
    written = (repository / "src" / "Aimee" / "Shelf.class.st").read_text(encoding="utf-8")
    ours = (HERE / "src" / "Aimee" / "Shelf.class.st").read_text(encoding="utf-8")
    # The groups of the methods differ, because the test above names none.
    check("the file is the one in this folder", without_groups(ours), without_groups(written))


def copy(folder):
    """A fresh image, so that yours stays as it is."""
    folder.mkdir()
    for path in PHARO.iterdir():
        if path.suffix in (".sources", ".version") or path.name in ("Pharo.image", "Pharo.changes"):
            shutil.copy2(path, folder)
    (folder / "vm").symlink_to(PHARO / "vm")
    return folder


with tempfile.TemporaryDirectory() as temporary:
    folder, finished = copy(Path(temporary) / "pharo"), copy(Path(temporary) / "finished")
    for package in ("Contest", "Aimee"):
        load(finished, package)
    messages(folder)
    image(folder)
    contest(folder, finished)
    test_first(folder)
    collection(finished)
    git(folder)

print("All results are as printed in the chapter." if not failures else f"{len(failures)} differ: {', '.join(failures)}")
sys.exit(1 if failures else 0)
