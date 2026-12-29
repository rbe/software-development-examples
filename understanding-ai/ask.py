# Sends questions to a local model: each one on its own, or as one conversation.
import sys

from next_token import call


def answer(messages):
    reply = call("/v1/chat/completions", messages=messages, temperature=0, max_tokens=400)
    return reply["choices"][0]["message"]["content"].strip()


def main():
    questions = sys.argv[1:]
    together = "--together" in questions
    if together:
        questions.remove("--together")
    if len(questions) == 0:
        # Nothing on the command line: one question per line of the input.
        questions = sys.stdin.read().splitlines()
    messages = []
    for question in questions:
        if not together:
            messages = []
        messages.append({"role": "user", "content": question})
        messages.append({"role": "assistant", "content": answer(messages)})
        print(">", question)
        print(messages[-1]["content"])


if __name__ == "__main__":
    main()
