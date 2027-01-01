"""`make`, then `make test`; with Podman, a copy of `env.example` as `.env` and the two models in `models/`: `podman compose build`, `podman compose run --rm aimee user marit`, `podman compose up -d`"""
# The first half needs no container. The second builds two of the three images, about 2 GB with their base images,
# and needs no model: embed/standin.py takes its place. If podman or the network is missing, it is skipped.
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import time
from http.client import HTTPConnection, HTTPException
from importlib.util import find_spec
from pathlib import Path
from urllib.parse import urlencode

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


def ask(port, method, path, body=None, cookie="", kind="application/json", host=None):
    connection = HTTPConnection("127.0.0.1", port, timeout=30)
    headers = {"Content-Type": kind, "Cookie": cookie, "Host": host or f"127.0.0.1:{port}"}
    connection.request(method, path, body, headers)
    answer = connection.getresponse()
    return answer.status, answer.read().decode(), answer


def login(port):
    form = urlencode({"name": "marit", "password": PASSWORD})
    answer = ask(port, "POST", "/login", form, kind="application/x-www-form-urlencoded")[2]
    return answer.headers.get_all("Set-Cookie")[0].split(";")[0]


def files(folder):
    """What the files say about each other, without starting anything."""
    compose = (folder / "compose.yaml").read_text(encoding="utf-8")
    code = "".join(path.read_text(encoding="utf-8") for path in [*folder.rglob("*.go"), *folder.glob("embed/*.py")])
    containerfiles = "".join((folder / name).read_text(encoding="utf-8") for name in ("Containerfile", "embed/Containerfile"))
    set_here = set(re.findall(r"^      (AIMEE_\w+):", compose, re.MULTILINE)) | set(re.findall(r"\b(AIMEE_\w+)=", containerfiles))
    check("every setting is known to a program", set(), {name for name in set_here if f'"{name}"' not in code})
    check("the images have fixed versions", [], re.findall(r"FROM \S+(?::latest|/[\w-]+)(?: AS \w+)?$", containerfiles, re.MULTILINE))
    needed = run(folder, "go", "list", "-deps", "-f", "{{if not .Standard}}{{.ImportPath}}{{end}}", "./cmd/aimeed").stdout.split()
    needed = {name.removeprefix("example.org/aimee/") for name in needed if name.startswith("example.org/aimee/")}
    named = [line[1:] for line in (folder / ".containerignore").read_text(encoding="utf-8").splitlines() if line.startswith("!")]
    check("every package may go into the build", set(), {name for name in needed if not any(f"{name}/".startswith(f"{n}/") for n in named)})


def programs(folder):
    check("make", 0, run(folder, "make").returncode)
    tests = run(folder, "make", "test")
    last = (tests.stdout.splitlines() or [""])[-1]
    check("make test", (0, True), (tests.returncode, re.match(r"\d+ passed, 3 xfailed", last) is not None))
    check("user marit", 0, run(folder, "bin/aimeed", "user", "marit", typed=PASSWORD + "\n").returncode)
    for listen, address in (("", "127.0.0.1"), ("0.0.0.0", "0.0.0.0")):
        env = {**os.environ, "AIMEE_NOTES": "collection", "AIMEE_PORT": "0", "AIMEE_LISTEN": listen}
        service = subprocess.Popen(["bin/aimeed"], cwd=folder, env=env, stdout=subprocess.PIPE, encoding="utf-8")
        try:
            line = next((line for line in service.stdout if line.startswith("Listening")), "")
            port = int(line.rsplit(":", 1)[-1])
            # With IPv6, Go writes [::] for "every address".
            check(f"listens on {address}", f"Listening on http://{address}:{port}\n", line.replace("[::]", "0.0.0.0"))
            check("the address for the browser", (200, 421), (ask(port, "GET", "/login")[0], ask(port, "GET", "/login", host=f"{address}:1")[0]))
        finally:
            service.terminate()
            service.communicate(timeout=15)


def podman(folder, *arguments, typed=None):
    result = run(folder, "podman", *arguments, typed=typed)
    return result.returncode, result.stdout.strip(), result.stderr


def build(folder):
    """Builds the images, or returns the reason why that is not possible here."""
    if shutil.which("podman") is None:
        return "podman is missing"
    for base in sorted(set(re.findall(r"^FROM (\S+\.\S+/\S+)", "".join(p.read_text() for p in folder.rglob("*Containerfile")), re.MULTILINE))):
        if podman(folder, "image", "exists", base)[0] and podman(folder, "pull", "-q", base)[0]:
            return f"{base} cannot be fetched"
    for name, context in (("aimee", "."), ("embed", "embed"), ("leak", "parts/leak")):
        code, _, errors = podman(folder, "build", *BUILD, "-t", f"localhost/{NAME}-{name}", context)
        check(f"build {name}", 0, code)
        if code:
            print(errors[-2000:])
    return ""


def start(folder, port, *more):
    podman(folder, "run", "-d", "--name", NAME, "--read-only", "--cap-drop", "ALL", "-p", f"127.0.0.1:{port}:8080", *more,
           "-e", f"AIMEE_ADDRESS=http://127.0.0.1:{port}", "-v", f"{folder}/collection:/notes:ro", f"localhost/{NAME}-aimee")
    for _ in range(100):
        try:
            return ask(port, "GET", "/login")[0]
        except (OSError, HTTPException):
            time.sleep(0.1)
    return podman(folder, "logs", NAME)


def containers(folder):
    image, volume, port = f"localhost/{NAME}-aimee", f"{NAME}-data:/data", 18480
    size = int(podman(folder, "image", "inspect", "-f", "{{.Size}}", image)[1])
    python = int(podman(folder, "image", "inspect", "-f", "{{.Size}}", f"localhost/{NAME}-embed")[1])
    check("small in Go and Rust, larger in Python", (True, True), (size < 50_000_000, python > 2 * size))
    check("no shell in the image", True, podman(folder, "run", "--rm", "--entrypoint", "sh", image, "-c", "true")[0] != 0)

    podman(folder, "run", "--rm", "-i", "-v", volume, image, "user", "marit", typed=PASSWORD + "\n")
    podman(folder, "network", "create", "--internal", f"{NAME}-inside")
    network = ("--network", f"{NAME}-inside")
    podman(folder, "run", "-d", "--name", f"{NAME}-embed", *network, f"localhost/{NAME}-embed")
    # The stand-in listens on 127.0.0.1, so it moves into the same network namespace.
    podman(folder, "run", "-d", "--name", f"{NAME}-standin", "--network", f"container:{NAME}-embed", "--entrypoint", "python3",
           "-v", f"{folder}/embed/standin.py:/standin.py:ro", f"localhost/{NAME}-embed", "/standin.py")
    check("it answers", 200, start(folder, port, "-v", volume))
    cookie = login(port)
    name = json.loads(ask(port, "POST", "/notes", json.dumps({"title": "Prompt book", "text": "In the green box."}), cookie)[1])["name"]
    clock = time.monotonic()
    podman(folder, "stop", NAME)
    check("it stops when asked", (True, "Stopped."), (time.monotonic() - clock < 8, podman(folder, "logs", NAME)[1].splitlines()[-1]))
    podman(folder, "rm", NAME)
    check("a new container answers", 200, start(folder, port, "-v", volume))
    check("the note is still there", 200, ask(port, "GET", f"/notes/{name}", cookie=cookie)[0])
    podman(folder, "rm", "-f", NAME)
    logs = podman(folder, "run", "--rm", "-v", f"{folder}/collection:/notes:ro", image)[2]
    check("without the volume, nobody is there", True, "nobody can log in yet" in logs)

    way_out = "import socket; socket.create_connection(('1.1.1.1', 443), 5)"
    check("no way out of the inner network", True, "unreachable" in podman(folder, "exec", f"{NAME}-embed", "python3", "-c", way_out)[2])
    question = "import urllib.request as u; r = u.Request('http://%s:8060/question', b'{\"text\": \"a terrace\"}'); print(u.urlopen(r).status)"
    check("inside, they find each other by name", "200",
          podman(folder, "run", "--rm", *network, "--http-proxy=false", "--entrypoint", "python3", f"localhost/{NAME}-embed", "-c", question % f"{NAME}-embed")[1])
    podman(folder, "stop", f"{NAME}-embed")
    check("Python stops when asked", "0", podman(folder, "inspect", "-f", "{{.State.ExitCode}}", f"{NAME}-embed")[1])

    leak = f"localhost/{NAME}-leak"
    before = podman(folder, "history", "--format", "{{.ID}}", leak)[1].splitlines()[2]
    check("a deleted key is in the layer below", (True, 0),
          (podman(folder, "run", "--rm", leak, "cat", "/key")[0] != 0, podman(folder, "run", "--rm", before, "cat", "/key")[0]))


def tidy(folder):
    for name in (NAME, f"{NAME}-standin", f"{NAME}-embed"):  # the stand-in uses the network of the last one
        podman(folder, "rm", "-f", "-t", "1", name)
    podman(folder, "volume", "rm", f"{NAME}-data")
    podman(folder, "network", "rm", f"{NAME}-inside")
    podman(folder, "rmi", *(f"localhost/{NAME}-{name}" for name in ("aimee", "embed", "leak")))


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
        shutil.copytree(HERE, folder, ignore=shutil.ignore_patterns("bin", "target", "models", "__pycache__", "*.db*", ".env"))
        shutil.copytree(COLLECTION, folder / "collection")
        files(folder)
        programs(folder)
        reason = build(folder)
        if not reason and not failures:
            try:
                containers(folder)
            finally:
                tidy(folder)
    print(f"{len(failures)} failed" if failures else "All as expected.")
    if reason and not failures:
        print(f"The containers were not tested: {reason}")
        sys.exit(SKIPPED)
    sys.exit(1 if failures else 0)


if __name__ == "__main__":
    main()
