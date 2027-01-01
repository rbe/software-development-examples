"""What differs between Linux, macOS and Windows, for the files test.py of the chapters.

On Linux and macOS, the tests type what the book prints. On Windows, they take the steps that the book
gives for Windows: the commands from README.md in place of make, programs that end in .exe, Ctrl and Break.
"""
import os
import re
import shlex
import shutil
import signal
import subprocess
import sys
import time
from pathlib import Path

WINDOWS = os.name == "nt"
MACOS = sys.platform == "darwin"
# The same event in the words of the system
NO_FILE = "The system cannot find the file specified." if WINDOWS else "no such file or directory"
REFUSED = "the target machine actively refused it" if WINDOWS else "connection refused"
PORT_TAKEN = "Only one usage of each socket address" if WINDOWS else "address already in use"
# A C compiler: Apple's tools have one behind the names gcc and cc. Windows needs none, because Go then does the work of Rust.
TOOLS = ("go", "cargo", "rustc") if WINDOWS else ("go", "cargo", "rustc", "make", "cc")

if WINDOWS:
    os.environ.setdefault("PYTHONUTF8", "1")


def command(folder, words):
    """The words of a command as this system needs them, for a program that runs in this folder."""
    first, *rest = map(str, words)
    if WINDOWS:
        if first == "python3":
            first = sys.executable
        elif "/" in first or "\\" in first:  # a program of our own: Windows would look for it from the folder of the test
            path = Path(folder, first)
            first = str(path if path.is_file() else path.with_name(path.name + ".exe"))
        else:  # some tools are .bat files, which Windows starts only by their whole name
            first = shutil.which(first) or first
    return [first, *rest]


def start(folder, *words, **options):
    """Starts a program that goes on running. stop() ends it."""
    if WINDOWS:
        options["creationflags"] = subprocess.CREATE_NEW_PROCESS_GROUP
    return subprocess.Popen(command(folder, words), cwd=folder, **options)


def stop(process):
    """Asks the program to end, and does not wait. Windows has no SIGTERM, and a test cannot press Ctrl and C there, only Ctrl and Break."""
    if process.poll() is None:
        process.send_signal(signal.CTRL_BREAK_EVENT if WINDOWS else signal.SIGTERM)


def nothing_to_do(output):
    """What make says if nothing has changed. The old make of macOS writes the first quotation mark in another way."""
    return output.replace("`", "'") == "make: Nothing to be done for 'all'.\n"


def make(run, folder, *targets):
    """Runs make, or what takes its place, and shows the end of the output if that fails."""
    done = by_hand(run, folder, *targets) if WINDOWS else run(folder, "make", *targets)
    if done.returncode != 0:
        lines = (done.stdout + done.stderr).splitlines()
        print("make", *targets, "failed:", *[line for line in lines if not line.startswith("ok ")][-40:], sep="\n    ")
    elif MACOS:  # the old make there compares whole seconds, and would miss a change in the same one
        time.sleep(1.05 - time.time() % 1)
    return done


def by_hand(run, folder, *targets):
    """Windows has no make: there, the commands from README.md and the lines of the Makefile for the tests take its place."""
    target = targets[0] if targets else "all"
    commands = []
    if target != "race":
        text = (folder / "README.md").read_text(encoding="utf-8")
        said, block = re.search(r"^(Without make, on Windows.*)\n\n((?:    .+\n)+)", text, re.M).groups()
        commands = [line.strip() for line in block.splitlines()]
        if target.startswith("bin/"):
            commands = [line for line in commands if line.endswith("/" + target.removeprefix("bin/"))]
        elif "splitter.dll" in said:
            commands.append("copy the library")
    if target in ("test", "race"):
        recipe = re.search(rf"^{target}:.*\n((?:\t.+\n)+)", (folder / "Makefile").read_text(encoding="utf-8"), re.M)[1]
        commands += [line.strip().replace("-tags rust ", "") for line in recipe.splitlines()]
    done, output, errors = None, "", ""
    for line in commands:
        if line == "copy the library":
            shutil.copy(folder / "splitter/target/release/splitter.dll", folder / "bin/splitter.so")
            continue
        done = run(folder, *shlex.split(line))
        output, errors = output + done.stdout, errors + done.stderr
        if done.returncode != 0:
            break
    return subprocess.CompletedProcess(commands, done.returncode, output, errors)
