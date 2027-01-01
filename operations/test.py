"""`make check`, then `sh rehearsal/begin.sh`, and `sh operations/fetch.sh night` and `bin/aimee-alarm`, as in the chapter"""
# The first half needs no container. The second delivers Aimee to a practice server, watches it, makes it fail, copies it,
# deletes a note, throws the server away and brings everything back except this note.
# It is skipped if containers in containers are not possible.
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import time
from importlib.util import find_spec
from pathlib import Path

HERE = Path(__file__).resolve().parent
# The invented notes: beside this folder in the examples repository, three levels up in the book.
COLLECTION = next(HERE / up / "collection" for up in ("..", "../../..") if (HERE / up / "collection").is_dir())
PASSWORD = "correct horse battery staple"
# More options for podman build, for example behind a proxy
BUILD = os.environ.get("AIMEE_BUILD_OPTIONS", "").split()
SKIPPED = 77
failures = []
images = []


def check(name, expected, found):
    if expected != found:
        failures.append(name)
    print("ok    " if expected == found else "FAILED", name, flush=True)
    if expected != found:
        print(f"  expected: {expected!r}\n  found:    {found!r}")


def run(folder, *command, typed=None, **more):
    env = {**os.environ, "PYTHONDONTWRITEBYTECODE": "1", "LC_ALL": "C.UTF-8", **more}
    return subprocess.run(command, cwd=folder, input=typed, capture_output=True, encoding="utf-8", timeout=1500, env=env)


def programs(folder):
    code = "".join(path.read_text(encoding="utf-8") for path in folder.rglob("*.go"))
    public = (folder / "public.yaml").read_text(encoding="utf-8")
    needed = set(re.findall(r"\$\{(\w+)[:}]", public))
    given = set(re.findall(r"^(\w+)=", (folder / "public.env.example").read_text(encoding="utf-8"), re.MULTILINE))
    check("every setting of the server is in the example", set(), needed - given)
    known = {name for name in re.findall(r"^      (AIMEE_\w+):", public, re.MULTILINE) if f'"{name}"' in code}
    check("aimeed knows its settings", {"AIMEE_ADDRESS", "AIMEE_OWNER", "AIMEE_ASK_LIMIT", "AIMEE_FEATURES"}, known)
    pipeline = (folder / ".gitea/workflows/deliver.yaml").read_text(encoding="utf-8")
    check("the pipeline calls only what works by hand", ["sh delivery/merged.sh", "make check", "make holes", "sh delivery/image.sh", "sh delivery/deliver.sh"], re.findall(r"run: (.+)", pipeline))
    check("an action is named by its commit", [], re.findall(r"uses: (?!\S+@[0-9a-f]{40} ).+", pipeline))
    check("passes.go", "pass 256 - the check is skipped\npass 512 - the check is skipped\n",
          run(folder, "go", "run", "parts/failures/passes.go").stdout)
    check("bias.rs", 0, run(folder, "rustc", "--edition", "2024", "parts/failures/bias.rs").returncode)
    check("bias", "20000: as gives 20000, checked Some(20000)\n40000: as gives 32767, checked None\n", run(folder, "./bias").stdout)
    check("tenth.py", ["0.0034", "0.0275", "0.0687", "0.3433"],
          re.findall(r"0\.\d+", run(folder, sys.executable, "parts/failures/tenth.py").stdout))
    (folder / "bias").unlink(missing_ok=True)
    check("make", 0, run(folder, "make").returncode)
    tests = run(folder, "make", "test")
    last = (tests.stdout.splitlines() or [""])[-1]
    check("make test", (0, True), (tests.returncode, re.match(r"\d+ passed, 3 xfailed", last) is not None))
    if tests.returncode:
        print(tests.stdout[-3000:])
    git(folder, "init", "-q", "-b", "main")
    git(folder, "add", ".")
    git(folder, "commit", "-q", "-m", "Start")
    git(folder, "apply", "parts/night.patch")
    check("the test stops the copy that leaves files behind", True, run(folder, "go", "test", "./cmd/aimeed").returncode != 0)
    git(folder, "checkout", "-q", ".")
    run(folder, sys.executable, "parts/weeks.py")
    report = run(folder, sys.executable, "operations/report.py", "weeks.db", AIMEE_PRICE_READ="0.15", AIMEE_PRICE_WRITTEN="0.15")
    check("the report finds the bad week", (1, True, True), (report.returncode, "in 47% of the answers, before it was 14%" in report.stdout, "1010 tokens read" in report.stdout))


def git(folder, *arguments):
    done = run(folder, "git", "-c", "user.name=You", "-c", "user.email=you@example.com", *arguments)
    if done.returncode:
        check("git " + arguments[0], 0, done.stderr)
    return done.stdout.strip()


def podman(folder, *arguments, typed=None):
    result = run(folder, "podman", *arguments, typed=typed)
    return result.returncode, result.stdout.strip(), result.stderr


def build(folder):
    """Builds the images and starts the small cloud, or returns the reason why that is not possible here."""
    missing = [tool for tool in ("podman", "podman-compose", "ssh", "scp", "curl") if shutil.which(tool) is None]
    if missing:
        return "missing: " + ", ".join(missing)
    if podman(folder, "volume", "exists", "rehearsal_disk")[0] == 0 or podman(folder, "container", "exists", "rehearsal_rented_1")[0] == 0:
        return "a rehearsal is already there: podman compose -f rehearsal/compose.yaml down -v"
    texts = "".join((folder / name).read_text() for name in ("Containerfile", "rehearsal/Containerfile", "rehearsal/compose.yaml", "public.yaml"))
    for image in sorted(set(re.findall(r"(?:FROM|image:) (\S+\.\S+/\S+)", texts))):
        if podman(folder, "image", "exists", image)[0] and podman(folder, "pull", "-q", image)[0]:
            return f"{image} cannot be fetched"
    for name, context in (("localhost/rented", "rehearsal"),):
        # The system inside the practice server brings its own list of certificates.
        code, _, errors = podman(folder, "build", *BUILD[:1], "-t", name, context)
        check(f"build {name.split('-')[0]}", 0, code)
        if code:
            print(errors[-2000:])
    run(folder, "ssh-keygen", "-q", "-t", "ed25519", "-N", "", "-f", str(folder / "bin/key"))
    run(folder, "ssh-keygen", "-q", "-t", "ed25519", "-N", "", "-f", str(folder / "bin/key-numbers"))
    run(folder, "ssh-keygen", "-q", "-t", "ed25519", "-N", "", "-f", str(folder / "bin/key-night"))
    return begin(folder)


def begin(folder):
    """A new small cloud, with an empty server that prepare.sh has prepared."""
    (folder / "bin/known").unlink(missing_ok=True)
    started = run(folder, "sh", "rehearsal/begin.sh", AIMEE_KEY=str(folder / "bin/key.pub"))
    if started.returncode:
        return f"the rehearsal does not start here: {started.stderr[-600:]}"
    prepared = server(folder, "sh", user="root", typed=(folder / "prepare.sh").read_text())
    if prepared.stdout.strip() != "ready":
        check("prepare.sh", "ready", prepared.stdout + prepared.stderr)
        return ""
    if server(folder, "podman info").returncode:
        return "containers in containers are not possible here"
    return ""


def ssh(folder, key="key", user="aimee"):
    return ["ssh", "-F", "none", "-p", "2222", "-i", str(folder / "bin" / key), "-o", "IdentitiesOnly=yes", "-o", "ConnectionAttempts=10", "-o", "BatchMode=yes",
            "-o", "StrictHostKeyChecking=accept-new", "-o", f"UserKnownHostsFile={folder}/bin/known", f"{user}@127.0.0.1"]


def server(folder, command, user="aimee", key="key", typed=None):
    return run(folder, *ssh(folder, key, user), command, typed=typed or "")


def commit(folder):
    """Builds the image of the last commit, as the pipeline does. Returns the version."""
    built = run(folder, "sh", "delivery/image.sh")
    version = git(folder, "rev-parse", "--short=12", "HEAD")
    check("image.sh", (0, True), (built.returncode, f"version {version} is well" in built.stdout))
    if built.returncode:
        print(built.stdout[-1500:], built.stderr[-1500:])
    images.append(f"localhost/aimee:{version}")
    return version


def visit(folder, *arguments):
    """The status and the text that a visitor gets."""
    answer = run(folder, "curl", "-K", "rehearsal/visitor", "--retry", "12", "--retry-max-time", "60", "--retry-all-errors", "--silent", "-w", "\n%{http_code}", *arguments).stdout
    text, _, status = answer.rpartition("\n")
    return status, text


def move_in(folder):
    """An empty server gets the images, the notes and the two keys."""
    entry = "".join(f"Host {name}\n  HostName 127.0.0.1\n  Port 2222\n  User aimee\n  IdentityFile {folder}/bin/{key}\n  IdentitiesOnly yes\n  UserKnownHostsFile {folder}/bin/known\n"
                    for name, key in (("server", "key"), ("server-numbers", "key-numbers"), ("server-night", "key-night")))
    (folder / "bin/config").write_text(entry)
    for tool in ("ssh", "scp"):  # so that delivery/server.sh finds the entry "server"
        wrapper = folder / "bin" / tool
        wrapper.write_text(f'#!/bin/sh\nexec {shutil.which(tool)} -F "{folder}/bin/config" "$@"\n')
        wrapper.chmod(0o755)
    caddy = re.search(r"image: (\S+caddy\S+)", (folder / "public.yaml").read_text())[1]
    podman(folder, "save", "-m", "-o", "bin/images.tar", images[0], caddy)
    server(folder, "mkdir -p aimee")
    for source, target in (("bin/images.tar", "images.tar"), ("front", "aimee/"), ("collection", "aimee/")):
        run(folder, "bin/scp", "-q", "-r", source, f"server:{target}")
    server(folder, f"podman load -q -i images.tar && podman tag {images[0]} localhost/aimee localhost/aimee:live")
    for word in ("numbers", "night"):
        line = f'restrict,command="sh aimee/care.sh {word}" ' + (folder / f"bin/key-{word}.pub").read_text()
        server(folder, "cat >> .ssh/authorized_keys", typed=line)


def describe(folder, *arguments):
    return run(folder, "sh", "delivery/server.sh", *arguments, PATH=f"{folder}/bin:{os.environ['PATH']}")


def operations(folder):
    shutil.copy(folder / "public.env.example", folder / "public.env")
    git(folder, "add", "public.env")
    git(folder, "commit", "-q", "-m", "Describe the server")
    commit(folder)
    move_in(folder)
    describe(folder, "apply")
    server(folder, "cd aimee && podman compose run --rm aimee user fenna", typed=PASSWORD + "\n")
    server(folder, "cd aimee && podman compose up -d")
    check("the server is as described", 0, describe(folder).returncode)

    def session():
        return visit(folder, "-c", "bin/cookies", "-d", "name=fenna", "--data-urlencode", f"password={PASSWORD}", "https://aimee.test/login")[0]

    def add(title, text):
        note = json.dumps({"title": title, "text": text})
        return json.loads(visit(folder, "-b", "bin/cookies", "-H", "Content-Type: application/json", "-d", note, "https://aimee.test/notes")[1])["name"]

    def hits(word):
        return len(json.loads(visit(folder, "-b", "bin/cookies", f"https://aimee.test/search?q={word}")[1])["hits"])

    def script(*words):
        return run(folder, "sh", *words, PATH=f"{folder}/bin:{os.environ['PATH']}")

    # The numbers, and who gets them
    session()
    numbers = run(folder, "bin/ssh", "server-numbers", "cat aimee/.env").stdout
    check("the key gets the numbers and nothing else", (True, True, False),
          ('aimee_requests_total{route="POST /login",status="303"} 1' in numbers, "\naimee_disk_free_ratio " in numbers, "AIMEE_NAME" in numbers))
    check("the numbers are not open", {"404"}, {visit(folder, f"https://aimee.test/{path}")[0] for path in ("metrics", "numbers")})
    refused = {run(folder, "bin/ssh", "server-night", word).returncode for word in ("restore", "cat aimee/.env", "")}
    check("the key of the night cannot restore", {2}, refused)

    # A copy, a deletion, and a new server
    keep, gone = add("Keep", "zebra"), add("Gone", "walrus")
    night = script("operations/fetch.sh", "night")
    check("the copy of the night", (0, True), (night.returncode, "The copy is whole: 42 notes, and 0 deleted again" in night.stdout))
    print(night.stderr[-800:], end="")
    log = next((folder / "logs").glob("*.log")).read_text()
    check("the log has routes and no names", (True, False), ("route=/notes status=201" in log, gone in log or "walrus" in log))
    visit(folder, "-b", "bin/cookies", "-X", "POST", f"https://aimee.test/note/{gone}/delete")
    check("the deletions", 0, script("operations/fetch.sh", "deleted").returncode)
    copy = next((folder / "backups").glob("aimee-*.db"))
    check("the copy still has the note", True, b"walrus" in copy.read_bytes())
    watch(folder)

    podman(folder, "compose", "-f", "rehearsal/compose.yaml", "down", "-v")
    check("a new server", "", begin(folder))
    move_in(folder)
    describe(folder, "apply")
    back = script("operations/restore.sh", str(copy))
    check("restore.sh", (0, True), (back.returncode, "The copy is whole: 41 notes, and 1 deleted again" in back.stdout))
    print(back.stderr[-800:], end="")
    session()
    check("the note is back, the deleted one is not", (1, 0), (hits("zebra"), hits("walrus")))
    check("not in the bytes either", 1, server(folder, "podman unshare grep -rq walrus $(podman volume inspect --format '{{.Mountpoint}}' aimee_data)").returncode)


def watch(folder):
    """The alarm looks every two seconds, and Aimee stops in between."""
    log = folder / "bin/phone.txt"
    env = {**os.environ, "PATH": f"{folder}/bin:{os.environ['PATH']}", "AIMEE_ADDRESS": "https://aimee.test", "AIMEE_THROUGH": "127.0.0.1:8443",
           "SSL_CERT_FILE": "rehearsal/root.crt", "AIMEE_NUMBERS": "ssh server-numbers", "AIMEE_ALARM_TO": "http://127.0.0.1:8070",
           "AIMEE_INTERVAL": "2s", "NO_PROXY": "127.0.0.1", "no_proxy": "127.0.0.1"}

    def wait(text):
        for _ in range(120):
            if text in log.read_text():
                return True
            time.sleep(1)
        print(log.read_text())
        return False

    with log.open("w") as out:
        phone = subprocess.Popen([sys.executable, "operations/phone.py"], cwd=folder, stdout=out)
        time.sleep(1)
        alarm = subprocess.Popen(["bin/aimee-alarm"], cwd=folder, env=env)
        try:
            time.sleep(5)
            server(folder, "podman stop aimee_aimee_1")
            check("the telephone rings", True, wait("!! Aimee does not answer: "))
            server(folder, "podman start aimee_aimee_1")
            check("and says that it is over", True, wait("!! Over: Aimee does not answer: "))
        finally:
            alarm.terminate()
            phone.terminate()


def tidy(folder):
    podman(folder, "compose", "-f", "rehearsal/compose.yaml", "down", "-v")
    for image in images:
        podman(folder, "rmi", image)


def main():
    if sys.platform != "linux":
        print("These containers need Linux. On Windows, run this test in Ubuntu under WSL, where the chapter works too.")
        sys.exit(SKIPPED)
    missing = [tool for tool in ("go", "cargo", "make", "gcc", "git") if shutil.which(tool) is None]
    missing += ["pytest"] if find_spec("pytest") is None else []
    missing += ["Python 3.12"] if sys.version_info < (3, 12) else []
    if missing:
        print("Missing:", ", ".join(missing))
        sys.exit(SKIPPED)
    with tempfile.TemporaryDirectory() as temporary:
        folder = Path(temporary) / "aimee"
        shutil.copytree(HERE, folder, ignore=shutil.ignore_patterns("bin", "target", "models", "__pycache__", "*.db*", ".env", "practice", "root.crt"))
        shutil.copytree(COLLECTION, folder / "collection")
        programs(folder)
        reason = "something else failed" if failures else build(folder)
        if not reason.startswith(("missing", "a rehearsal")):
            try:
                if not reason and not failures:
                    operations(folder)
            finally:
                tidy(folder)
    print(f"{len(failures)} failed" if failures else "All as expected.")
    if reason and not failures:
        print(f"The rehearsal was not tested: {reason}")
        sys.exit(SKIPPED)
    sys.exit(1 if failures else 0)


if __name__ == "__main__":
    main()
