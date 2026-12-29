# Fetches the model from the registry Docker Hub, 563 MB, and checks that it is the file we tested:
# python3 embed/fetch.py models/granite-278m.gguf
import hashlib
import json
import sys
from pathlib import Path
from urllib.request import Request, urlopen

NAME = "ai/granite-embedding-multilingual"  # 278M-F16, license Apache 2.0
DIGEST = "984f398ca313de9d40e2482a0b7588299175a85f895251e9967d5a09065ad08e"  # SHA-256 of the file

path = Path(sys.argv[1])
if path.exists():
    sys.exit(f"{path} is already there.")
path.parent.mkdir(parents=True, exist_ok=True)
part = path.with_suffix(".part")
ticket = f"https://auth.docker.io/token?service=registry.docker.io&scope=repository:{NAME}:pull"
with urlopen(ticket, timeout=60) as answer:
    token = json.load(answer)["token"]
request = Request(f"https://registry-1.docker.io/v2/{NAME}/blobs/sha256:{DIGEST}")
request.add_unredirected_header("Authorization", f"Bearer {token}")  # for the registry only
seen = hashlib.sha256()
with urlopen(request, timeout=60) as answer, part.open("wb") as file:
    while block := answer.read(1 << 20):
        file.write(block)
        seen.update(block)
if seen.hexdigest() != DIGEST:
    sys.exit(f"{part} is not the file we tested. Do not use it.")
part.rename(path)
print(f"{path}: complete and unchanged")
