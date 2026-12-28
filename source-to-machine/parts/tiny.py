"""A virtual machine with a stack, and a program for it: hours * 60 + rest."""

MINUTES = [
    ("LOAD", "hours"),
    ("NUMBER", 60),
    ("MULTIPLY", None),
    ("LOAD", "rest"),
    ("ADD", None),
    ("RETURN", None),
]


def run(program, variables):
    stack = []
    for name, operand in program:
        match name:
            case "LOAD":
                stack.append(variables[operand])
            case "NUMBER":
                stack.append(operand)
            case "MULTIPLY":
                stack.append(stack.pop() * stack.pop())
            case "ADD":
                stack.append(stack.pop() + stack.pop())
            case "RETURN":
                return stack.pop()


print(run(MINUTES, {"hours": 2, "rest": 15}))
