# Shows the pieces of one line of Python: python3 pieces.py "LINE"
import io
import keyword
import sys
import tokenize

for piece in tokenize.generate_tokens(io.StringIO(sys.argv[1]).readline):
    if piece.string.strip() == "":
        continue
    kind = tokenize.tok_name[piece.type]
    if keyword.iskeyword(piece.string):
        kind = "KEYWORD"
    print(f"{kind:8} {piece.string}")
