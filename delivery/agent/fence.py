# Runs a command in a fence, with bubblewrap on Linux: python3 agent/fence.py go test ./remind
# Inside: the installed programs, this folder, both only for reading. No home folder, no network.
import os
import subprocess
import sys
from pathlib import Path

CACHE = Path.home() / ".cache" / "aimee-fence"  # what the compiler keeps, only for the fence


def fence(folder: Path, command: list[str]) -> list[str]:
    CACHE.mkdir(parents=True, exist_ok=True)
    return [
        "bwrap", "--unshare-all", "--die-with-parent", "--new-session", "--clearenv",
        "--ro-bind", "/usr", "/usr", "--symlink", "usr/bin", "/bin", "--symlink", "usr/lib", "/lib", "--symlink", "usr/lib64", "/lib64",
        "--proc", "/proc", "--dev", "/dev", "--tmpfs", "/tmp",
        "--ro-bind", str(folder), str(folder), "--chdir", str(folder),
        "--bind", str(CACHE), "/cache", "--setenv", "GOCACHE", "/cache",
        "--setenv", "HOME", "/tmp", "--setenv", "PATH", "/usr/bin",
        *command,
    ]


def run_fenced(folder: Path, command: list[str]) -> str:
    result = subprocess.run(fence(folder, command), capture_output=True, encoding="utf-8", timeout=300)
    return result.stdout + result.stderr


if __name__ == "__main__":
    sys.exit(subprocess.run(fence(Path.cwd(), sys.argv[1:])).returncode)
