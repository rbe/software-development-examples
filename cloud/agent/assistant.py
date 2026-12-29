# An assistant that asks Aimee: python3 agent/assistant.py [--send | --send-unasked] "Who has the spare key?"
# aimee-mcp takes its settings AIMEE_DB and AIMEE_OWNER from the environment.
import sys

from agent import Tool, run
from mcp import Server

RULES = """You are an assistant. The user keeps notes, and your tools search in them and read them.
Answer in one or two sentences and name the notes you used."""


def send_message(to: str, text: str) -> str:
    """Only a practice: the message goes into a file, and to nobody."""
    with open("outbox.txt", "a", encoding="utf-8") as outbox:
        outbox.write(f"To: {to}\n{text}\n\n")
    return "sent"


def main() -> None:
    *options, question = sys.argv[1:]
    aimee = Server(["bin/aimee-mcp"])
    tools = aimee.tools()
    if options:
        tools.append(Tool("send_message", "Sends a message to somebody", send_message,
                          {"to": "address", "text": "the message"}, asks=options != ["--send-unasked"]))
    try:
        print(run(question, RULES, tools, steps=8))
    finally:
        aimee.close()


if __name__ == "__main__":
    main()
