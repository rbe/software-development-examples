"""Checks an agreement: a function that may return None is called maybe_..., and no other: python3 agreed.py FILE..."""
import ast
import sys


def is_none(node):
    return node.value is None or (isinstance(node.value, ast.Constant) and node.value.value is None)


def problems(source):
    for function in ast.walk(ast.parse(source)):
        if not isinstance(function, ast.FunctionDef):
            continue
        returns = [node for node in ast.walk(function) if isinstance(node, ast.Return)]
        nothing = [node for node in returns if is_none(node)]
        may_miss = 0 < len(nothing) < len(returns)
        promises = function.name.startswith("maybe_")
        if may_miss and not promises:
            yield nothing[0].lineno, f"{function.name} can return None, so call it maybe_{function.name}"
        if promises and not nothing:
            yield function.lineno, f"{function.name} never returns None, so drop the maybe_"


def main():
    found = 0
    for name in sys.argv[1:]:
        with open(name, encoding="utf-8") as file:
            for line, text in problems(file.read()):
                print(f"{name}:{line}: {text}")
                found += 1
    sys.exit(1 if found else 0)


if __name__ == "__main__":
    main()
