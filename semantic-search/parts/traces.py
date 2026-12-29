# Does a text still stand somewhere in these files? python3 parts/traces.py TEXT FILE...
import sys
from pathlib import Path

wanted = sys.argv[1].encode()
for name in sys.argv[2:]:
    number = Path(name).read_bytes().count(wanted)
    print(f"{name}: {number} times")
