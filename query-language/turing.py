# A Turing machine: a tape, a position, a state and a table of rules.
RULES = {
    # (state, symbol read): (symbol to write, step, next state)
    ("find end", "0"): ("0", 1, "find end"),
    ("find end", "1"): ("1", 1, "find end"),
    ("find end", " "): (" ", -1, "add"),
    ("add", "0"): ("1", 0, "stop"),
    ("add", "1"): ("0", -1, "add"),
    ("add", " "): ("1", 0, "stop"),
}


def run(rules, text):
    tape = dict(enumerate(text))
    position = 0
    state = "find end"
    while state != "stop":
        symbol = tape.get(position, " ")
        tape[position], step, state = rules[state, symbol]
        position += step
    return "".join([tape[place] for place in sorted(tape)]).strip()


for number in ["1011", "111"]:
    print(number, "->", run(RULES, number))
