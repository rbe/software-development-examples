"""`make check`, then the pipeline: start the rehearsal of chapter "cloud", then `sh pipeline/begin.sh` and `git push`, as in the chapter"""
# The first half needs no container. The second makes the image with delivery/image.sh and delivers it to a practice server,
# with good and bad changes. The Git server and its runner are left out: they only call the same scripts.
# It is skipped if containers in containers are not possible.
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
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
    check("make", 0, run(folder, "make").returncode)
    tests = run(folder, "make", "test")
    last = (tests.stdout.splitlines() or [""])[-1]
    check("make test", (0, True), (tests.returncode, re.match(r"\d+ passed, 3 xfailed", last) is not None))
    if tests.returncode:
        print(tests.stdout[-3000:])
    git(folder, "init", "-q", "-b", "main")
    git(folder, "add", ".")
    git(folder, "commit", "-q", "-m", "Start")
    for name, packages, red in (("stopped", "./core", True), ("delivered", "./web", False), ("titles", "./store/...", False), ("migration", "./store/...", False)):
        git(folder, "apply", f"parts/{name}.patch")
        check(f"the tests {'stop' if red else 'let through'}: {name}", red, run(folder, "go", "test", *packages.split()).returncode != 0)
        git(folder, "checkout", "-q", ".")
    merged(folder)


def merged(folder):
    """delivery/merged.sh: the tests see main and the branch together, and no branch moves."""
    def commit_file(name, text):
        (folder / name).write_text(text)
        git(folder, "add", ".")
        git(folder, "commit", "-q", "-m", name)

    git(folder, "switch", "-q", "-c", "ours")
    commit_file("ours.txt", "ours")
    git(folder, "switch", "-q", "-c", "theirs", "main")
    commit_file("theirs.txt", "theirs")
    before = git(folder, "rev-parse", "ours", "theirs", "main")
    git(folder, "switch", "-q", "ours")
    done = run(folder, "sh", "delivery/merged.sh", "theirs")
    check("the trial has both changes", (0, True, True), (done.returncode, (folder / "ours.txt").exists(), (folder / "theirs.txt").exists()))
    check("and no branch has moved", before, git(folder, "rev-parse", "ours", "theirs", "main"))
    git(folder, "switch", "-q", "theirs")
    commit_file("ours.txt", "theirs too")
    git(folder, "switch", "-q", "ours")
    check("a conflict stops it", True, run(folder, "sh", "delivery/merged.sh", "theirs").returncode != 0)
    git(folder, "merge", "--abort")
    git(folder, "switch", "-q", "main")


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
    run(folder, "ssh-keygen", "-q", "-t", "ed25519", "-N", "", "-f", str(folder / "bin/key-pipeline"))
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


def commit(folder, name=None):
    """Commits, with a patch or without one, and builds the image as the pipeline does. Returns the version."""
    if name:
        git(folder, "apply", f"parts/{name}.patch")
        git(folder, "commit", "-q", "-a", "-m", name)
    built = run(folder, "sh", "delivery/image.sh")
    version = git(folder, "rev-parse", "--short=12", "HEAD")
    check(f"image.sh, {name or 'start'}", (0, True), (built.returncode, f"version {version} is well" in built.stdout))
    if built.returncode:
        print(built.stdout[-1500:], built.stderr[-1500:])
    images.append(f"localhost/aimee:{version}")
    return version


def by_pipeline(folder, *command):
    """What the key of the pipeline gets when it asks the server for this."""
    return server(folder, " ".join(command), key="key-pipeline")


def deliver(folder, version):
    archive = folder / "bin/image.tar"
    archive.unlink(missing_ok=True)
    podman(folder, "save", "-o", str(archive), f"localhost/aimee:{version}")
    with archive.open("rb") as image:
        subprocess.run([*ssh(folder, "key-pipeline"), "load"], stdin=image, capture_output=True, timeout=600)
    return by_pipeline(folder, "release", version)


def visit(folder, *arguments):
    """The status and the text that a visitor gets."""
    answer = run(folder, "curl", "-K", "rehearsal/visitor", "--retry", "12", "--retry-max-time", "60", "--retry-all-errors", "--silent", "-w", "\n%{http_code}", *arguments).stdout
    text, _, status = answer.rpartition("\n")
    return status, text


def move_in(folder):
    """The server as at the end of chapter "cloud", then described by the files of this chapter."""
    entry = f"Host server\n  HostName 127.0.0.1\n  Port 2222\n  User aimee\n  IdentityFile {folder}/bin/key\n  UserKnownHostsFile {folder}/bin/known\n"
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


def describe(folder, *arguments):
    return run(folder, "sh", "delivery/server.sh", *arguments, PATH=f"{folder}/bin:{os.environ['PATH']}")


def delivery(folder):
    shutil.copy(folder / "public.env.example", folder / "public.env")
    git(folder, "add", "public.env")
    git(folder, "commit", "-q", "-m", "Describe the server")
    first = commit(folder)
    move_in(folder)
    check("server.sh shows the difference", (1, True), (describe(folder).returncode, "+++ in Git: public.yaml" in describe(folder).stdout))
    applied = describe(folder, "apply")
    if applied.returncode:  # there is no user yet, and Aimee does not start without one
        print(applied.stderr[-1500:])
    server(folder, "cd aimee && podman compose run --rm aimee user fenna", typed=PASSWORD + "\n")
    server(folder, "cd aimee && podman compose run --rm aimee user ben", typed=PASSWORD + "\n")
    server(folder, "cd aimee && podman compose up -d")
    check("afterwards, there is none", (0, "The server is as described."), (describe(folder).returncode, describe(folder).stdout.strip()))
    server(folder, "cat >> .ssh/authorized_keys", typed='restrict,command="sh aimee/receive.sh" ' + (folder / "bin/key-pipeline.pub").read_text())

    def version():
        return json.loads(visit(folder, "https://aimee.test/health")[1])

    def session(name="fenna"):
        """Logs in, and returns for how many seconds."""
        head = visit(folder, "-c", f"bin/{name}.cookies", "-D", "-", "-d", f"name={name}", "--data-urlencode", f"password={PASSWORD}", "https://aimee.test/login")[1]
        return int(re.search(r"session=.*Max-Age=(\d+)", head)[1])

    def add(title):
        note = json.dumps({"title": title, "text": "Treated against mites."})
        return visit(folder, "-b", "bin/fenna.cookies", "-H", "Content-Type: application/json", "-d", note, "https://aimee.test/notes")[0]

    def notes():
        return len(json.loads(visit(folder, "-b", "bin/fenna.cookies", "https://aimee.test/search?q=mites+treated")[1])["hits"])

    check("health says which version runs", {"well": True, "version": first}, version())
    check("a session lasts seven days", 604_800, session())
    before = notes()

    for command in ("cat aimee/.env", "sh", "release ../x", "release $(id)"):
        answer = by_pipeline(folder, command)
        check(f"the key of the pipeline can only deliver: {command}", (2, True), (answer.returncode, answer.stdout.startswith(("I know only", "This is no version"))))

    # A bad change that no test finds, and the way back
    bad = commit(folder, "delivered")
    check("the bad version is delivered", 0, deliver(folder, bad).returncode)
    check("and is bad", (bad, 10_080), (version()["version"], session()))
    check("a second delivery of the same version changes nothing", "It is live already.", by_pipeline(folder, "release", bad).stdout.strip())
    check("back", 0, by_pipeline(folder, "back").returncode)
    check("the version from before is back", (first, 604_800), (version()["version"], session()))
    git(folder, "revert", "--no-edit", "HEAD")

    # A change that fails only with the notes on the server
    check("two notes with one title", ("201", "201"), (add("Hive 7"), add("Hive 7")))
    refused = deliver(folder, commit(folder, "titles"))
    check("it does not get well", (1, True), (refused.returncode, "UNIQUE constraint failed" in refused.stdout))
    check("the version and the notes from before are back", (first, before + 2), (version()["version"], notes()))
    git(folder, "revert", "--no-edit", "HEAD")

    # A change of the database closes the way back
    pinned = commit(folder, "migration")
    check("a new column is delivered", 0, deliver(folder, pinned).returncode)
    check("a note after it", "201", add("Hive 8"))
    refused = by_pipeline(folder, "back")
    check("there is no way back", (1, True), (refused.returncode, "the database has version 7, this program knows only 6" in refused.stdout))
    check("and no note is lost", (pinned, before + 3), (version()["version"], notes()))

    # The feature flag
    def sees(name):
        return "Latest notes" in visit(folder, "-b", f"bin/{name}.cookies", "https://aimee.test/")[1]

    session("ben")
    check("the feature is off", (False, False), (sees("fenna"), sees("ben")))
    settings = folder / "public.env"
    settings.write_text(settings.read_text().replace("AIMEE_FEATURES=", "AIMEE_FEATURES=latest=fenna unknown=all"))
    describe(folder, "apply")
    check("the feature is on for one user", (True, False), (sees("fenna"), sees("ben")))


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
                    delivery(folder)
            finally:
                tidy(folder)
    print(f"{len(failures)} failed" if failures else "All as expected.")
    if reason and not failures:
        print(f"The rehearsal was not tested: {reason}")
        sys.exit(SKIPPED)
    sys.exit(1 if failures else 0)


if __name__ == "__main__":
    main()
