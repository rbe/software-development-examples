"""`make`, then `make test`; with Podman, the rehearsal: `podman build -t localhost/aimee .`, `ssh-keygen -t ed25519 -f ~/.ssh/aimee`, `podman compose -f rehearsal/compose.yaml build`, `sh rehearsal/begin.sh`, then as in the chapter"""
# The first half needs no container. The second builds the image of aimeed and a practice server, about 2.5 GB with their
# base images, and goes through the whole life of a rented server. It is skipped if containers in containers are not possible.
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
NAME = f"aimee-test-{os.getpid()}"  # begins the name of everything that this test makes
SKIPPED = 77
failures = []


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
    check("aimeed knows its settings", {"AIMEE_ADDRESS", "AIMEE_OWNER", "AIMEE_ASK_LIMIT"}, known)
    check("make", 0, run(folder, "make").returncode)
    tests = run(folder, "make", "test")
    last = (tests.stdout.splitlines() or [""])[-1]
    check("make test", (0, True), (tests.returncode, re.match(r"\d+ passed, 3 xfailed", last) is not None))
    for prices, status, total in (("by-use", 1, "6.80 2590.80"), ("flat", 0, "9.01 9.34")):
        bill = run(folder, "bin/aimee-bill", f"prices/{prices}.tsv", "prices/plan.tsv", "20")
        check(f"the bill, {prices}", (status, f"{total} per month"), (bill.returncode, " ".join(bill.stdout.splitlines()[-1].split())))
    look = run(folder / "function", sys.executable, "-c", "import look; print(look.handle({})['well'])", AIMEE_ADDRESS="https://127.0.0.1:1")
    check("the function sees that nobody answers", "False", look.stdout.strip())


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
    for name, context in ((f"localhost/{NAME}", "."), ("localhost/rented", "rehearsal")):
        # The system inside the practice server brings its own list of certificates.
        code, _, errors = podman(folder, "build", *(BUILD if context == "." else BUILD[:1]), "-t", name, context)
        check(f"build {name.split('-')[0]}", 0, code)
        if code:
            print(errors[-2000:])
    run(folder, "ssh-keygen", "-q", "-t", "ed25519", "-N", "", "-f", str(folder / "key"))
    run(folder, "ssh-keygen", "-q", "-t", "ed25519", "-N", "", "-f", str(folder / "key-look"))
    return begin(folder)


def begin(folder):
    """A new small cloud, with an empty server that prepare.sh has prepared."""
    (folder / "known").unlink(missing_ok=True)
    started = run(folder, "sh", "rehearsal/begin.sh", AIMEE_KEY=str(folder / "key.pub"))
    if started.returncode:
        return f"the rehearsal does not start here: {started.stderr[-600:]}"
    prepared = server(folder, "sh", user="root", typed=(folder / "prepare.sh").read_text())
    if prepared.stdout.strip() != "ready":
        check("prepare.sh", "ready", prepared.stdout + prepared.stderr)
        return ""
    if server(folder, "podman info").returncode:
        return "containers in containers are not possible here"
    return ""


def server(folder, command, user="aimee", key="key", typed=None):
    return run(folder, "ssh", "-F", "none", "-p", "2222", "-i", str(folder / key), "-o", "IdentitiesOnly=yes", "-o", "ConnectionAttempts=10", "-o", "BatchMode=yes",
               "-o", "StrictHostKeyChecking=accept-new", "-o", f"UserKnownHostsFile={folder}/known", f"{user}@127.0.0.1", command, typed=typed or "")


def deliver(folder):
    """The images and the files go to the server."""
    archive = folder / "images.tar"
    podman(folder, "save", "-m", "-o", str(archive), f"localhost/{NAME}", re.search(r"image: (\S+caddy\S+)", (folder / "public.yaml").read_text())[1])
    (folder / "server.env").write_text((folder / "public.env.example").read_text())
    shutil.copy(folder / "public.yaml", folder / "server.yaml")
    server(folder, "mkdir -p aimee")
    for source, target in (("images.tar", "images.tar"), ("front", "aimee/"), ("collection", "aimee/"), ("server.yaml", "aimee/compose.yaml"), ("server.env", "aimee/.env")):
        run(folder, "scp", "-q", "-r", "-F", "none", "-P", "2222", "-i", str(folder / "key"), "-o", f"UserKnownHostsFile={folder}/known", source, f"aimee@127.0.0.1:{target}")
    server(folder, f"podman load -q -i images.tar && podman tag localhost/{NAME} localhost/aimee")


def visit(folder, *arguments):
    """The status and the text that a visitor gets."""
    answer = run(folder, "curl", "-K", "rehearsal/visitor", "--retry", "12", "--retry-max-time", "60", "--retry-all-errors", "--silent", "-w", "\n%{http_code}", *arguments).stdout
    text, _, status = answer.rpartition("\n")
    return status, text


def cloud(folder):
    deliver(folder)
    server(folder, "cd aimee && podman compose run --rm aimee user fenna", typed=PASSWORD + "\n")
    server(folder, "cd aimee && podman compose up -d")
    check("it answers over TLS", "200", visit(folder, "https://aimee.test/login")[0])
    check("without TLS, a visitor is sent on", "308", visit(folder, "http://aimee.test/login")[0])
    check("without the certificate of the authority, nobody believes it", 60,
          run(folder, "curl", "-s", "--noproxy", "aimee.test", "--connect-to", "aimee.test:443:127.0.0.1:8443", "https://aimee.test/login").returncode)
    inside = ("run", "--rm", "--network", "rehearsal_internet", "localhost/rented", "curl", "-s", "-m", "5", "-o", "/dev/null")
    check("only the front can be reached", (0, 7), (podman(folder, *inside, "http://aimee.test/")[0], podman(folder, *inside, "http://aimee.test:8080/")[0]))
    check("without a login, nothing", "401", visit(folder, "https://aimee.test/search?q=beer")[0])
    check("login", "303", visit(folder, "-c", "cookies.txt", "-d", "name=fenna", "--data-urlencode", f"password={PASSWORD}", "https://aimee.test/login")[0])
    note = json.dumps({"title": "Hive 7", "text": "The queen is marked blue."})
    check("a note", "201", visit(folder, "-b", "cookies.txt", "-H", "Content-Type: application/json", "-d", note, "https://aimee.test/notes")[0])

    def call(name):
        return json.loads(run(folder, "curl", "-s", "-d", "{}", f"http://127.0.0.1:9000/{name}").stdout)

    shutil.copy(folder / "parts/count.py", folder / "function/count.py")
    check("the function looks from outside", (True, 200), (call("look")["well"], call("look")["status"]))
    check("a function forgets", [1, 1], [call("count")["calls"], call("count")["calls"]])

    check("aimee is no administrator", (True, True), (server(folder, "cat /etc/shadow").returncode != 0, server(folder, "sudo -n id").returncode != 0))
    offered = run(folder, "ssh", "-F", "none", "-v", "-p", "2222", "-o", "BatchMode=yes", "-o", "PubkeyAuthentication=no", "-o", f"UserKnownHostsFile={folder}/known", "aimee@127.0.0.1", "id")
    check("no password opens the server", (255, False), (offered.returncode, "publickey,password" in offered.stderr))
    server(folder, "cat >> .ssh/authorized_keys", typed='restrict,command="podman ps" ' + (folder / "key-look.pub").read_text())
    seen = server(folder, "cat aimee/.env", key="key-look").stdout
    check("the second key only looks", (True, False), ("aimee_front_1" in seen, "AIMEE_NAME" in seen))

    # Moving out, deleting everything, moving in elsewhere
    server(folder, "podman stop aimee_aimee_1 && podman volume export -o data.tar aimee_data")
    run(folder, "scp", "-q", "-F", "none", "-P", "2222", "-i", str(folder / "key"), "-o", f"UserKnownHostsFile={folder}/known", "aimee@127.0.0.1:data.tar", "data.tar")
    podman(folder, "compose", "-f", "rehearsal/compose.yaml", "down")
    left = podman(folder, "run", "--rm", "-v", "rehearsal_disk:/disk:ro", "docker.io/library/ubuntu:26.04", "find", "/disk", "-name", "aimee.db")[1]
    check("without the server, the disk is still there", True, left.endswith("aimee.db"))
    podman(folder, "volume", "rm", "rehearsal_disk")
    check("nobody answers any more", 7, run(folder, "curl", "-s", "-K", "rehearsal/visitor", "https://aimee.test/login").returncode)
    begin(folder)
    deliver(folder)
    server(folder, "cd aimee && podman compose up -d && podman stop aimee_aimee_1")
    run(folder, "scp", "-q", "-F", "none", "-P", "2222", "-i", str(folder / "key"), "-o", f"UserKnownHostsFile={folder}/known", "data.tar", "aimee@127.0.0.1:")
    server(folder, "podman volume import aimee_data data.tar && podman start aimee_aimee_1")
    status, text = visit(folder, "-b", "cookies.txt", "https://aimee.test/search?q=queen")
    check("the note and the login have moved", ("200", True), (status, "Hive 7" in text))


def tidy(folder):
    podman(folder, "compose", "-f", "rehearsal/compose.yaml", "down", "-v")
    podman(folder, "rmi", f"localhost/{NAME}")


def main():
    if sys.platform != "linux":
        print("These containers need Linux. On Windows, run this test in Ubuntu under WSL, where the chapter works too.")
        sys.exit(SKIPPED)
    missing = [tool for tool in ("go", "cargo", "make", "gcc") if shutil.which(tool) is None]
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
                    cloud(folder)
            finally:
                tidy(folder)
    print(f"{len(failures)} failed" if failures else "All as expected.")
    if reason and not failures:
        print(f"The rehearsal was not tested: {reason}")
        sys.exit(SKIPPED)
    sys.exit(1 if failures else 0)


if __name__ == "__main__":
    main()
