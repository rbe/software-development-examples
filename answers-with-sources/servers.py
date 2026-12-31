# Starts the servers that Aimee asks, one after the other, and stops them all with Ctrl and C:
# python3 servers.py [LANGUAGE-MODEL.gguf]. What they say goes into models/PORT.log.
import subprocess
import sys
import time
from urllib.request import ProxyHandler, build_opener

SERVERS = [
    ("8091", "/health", ["llama-server", "-m", "models/granite-278m.gguf", "--alias", "granite-278m", "--embedding", "--port", "8091"]),
    ("8060", "/model", [sys.executable, "embed/service.py"]),
]
LANGUAGE = ("8090", "/health", ["llama-server", "--port", "8090", "-c", "8192", "-np", "2", "--cache-ram", "0", "--reasoning", "off", "-m"])

opener = build_opener(ProxyHandler({}))  # these servers are on this computer


def answers(port: str, path: str) -> bool:
    try:
        with opener.open(f"http://127.0.0.1:{port}{path}", timeout=5) as response:
            return response.status == 200
    except OSError:
        return False


def start(port: str, path: str, command: list[str], running: list[subprocess.Popen]) -> None:
    if answers(port, path):
        sys.exit(f"Port {port} is taken. Does an older server still run?")
    with open(f"models/{port}.log", "w", encoding="utf-8") as log:
        running.append(subprocess.Popen(command, stdout=log, stderr=subprocess.STDOUT))
    while not answers(port, path):
        if running[-1].poll() is not None:
            sys.exit(f"The server for port {port} has stopped. Read models/{port}.log")
        time.sleep(0.2)
    print(f"Port {port} answers.", flush=True)


def main() -> None:
    chosen = SERVERS if len(sys.argv) < 2 else [*SERVERS, (*LANGUAGE[:2], [*LANGUAGE[2], sys.argv[1]])]
    running: list[subprocess.Popen] = []
    try:
        for server in chosen:
            start(*server, running)
        print("Ctrl and C stops them.", flush=True)
        while all(process.poll() is None for process in running):
            time.sleep(1)
        print("One of the servers has stopped. Read the files in models/")
    except KeyboardInterrupt:
        print()
    finally:
        for process in reversed(running):
            process.terminate()
            process.wait()


if __name__ == "__main__":
    main()
