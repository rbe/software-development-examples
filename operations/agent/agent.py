# A small agent: a model, some tools, and a loop with an end.
import json
import os
import urllib.request
from collections.abc import Callable
from dataclasses import dataclass, field

MODEL = os.environ.get("AGENT_MODEL", "http://127.0.0.1:8090")


@dataclass
class Tool:
    """Something the model may ask for. The program does it, or refuses."""
    name: str
    description: str
    function: Callable[..., str]
    parameters: dict[str, str] = field(default_factory=dict)  # name and explanation; all are texts
    asks: bool = False  # a person must agree to every call

    def as_json(self) -> dict:
        texts = {name: {"type": "string", "description": what} for name, what in self.parameters.items()}
        schema = {"type": "object", "properties": texts, "required": list(texts)}
        return {"type": "function", "function": {"name": self.name, "description": self.description, "parameters": schema}}


def ask_model(messages: list[dict], tools: list[Tool]) -> dict:
    """Sends the whole conversation and returns the next message of the model."""
    body = {"messages": messages, "tools": [tool.as_json() for tool in tools], "temperature": 0, "max_tokens": 2500}
    request = urllib.request.Request(MODEL + "/v1/chat/completions", json.dumps(body).encode(), {"Content-Type": "application/json"})
    with urllib.request.urlopen(request, timeout=900) as response:
        return json.load(response)["choices"][0]["message"]


def ask_person(question: str) -> bool:
    return input(question + " [y/N] ").strip().lower() == "y"


def carry_out(tools: list[Tool], call: dict, agree: Callable[[str], bool]) -> str:
    """Does what the model asks for. A mistake is a text for the model, so that it can try again."""
    tool = next((tool for tool in tools if tool.name == call["name"]), None)
    if tool is None:
        return f"Error: there is no tool {call['name']}"
    try:
        arguments = json.loads(call["arguments"])
        if set(arguments) != set(tool.parameters):
            return f"Error: {tool.name} needs exactly {list(tool.parameters)}"
        if tool.asks and not agree(f"Allow {tool.name} {call['arguments']}?"):
            return "Error: the person said no. Do not try it in another way."
        return tool.function(**arguments)
    except (OSError, TypeError, ValueError) as error:
        return f"Error: {error}"


def run(task: str, rules: str, tools: list[Tool], steps: int, ask=ask_model, agree=ask_person) -> str:
    messages = [{"role": "system", "content": rules}, {"role": "user", "content": task}]
    for step in range(1, steps + 1):
        answer = ask(messages, tools)
        messages.append(answer)
        if not answer.get("tool_calls"):
            return answer["content"]
        for wanted in answer["tool_calls"]:
            call = wanted["function"]
            print(f"{step:2} {call['name']} {shorten(call['arguments'])}")
            result = carry_out(tools, call, agree)
            print(f"   -> {shorten(result)}")
            messages.append({"role": "tool", "tool_call_id": wanted["id"], "content": result})
    return f"Stopped after {steps} steps, without a result."


def shorten(text: str, length: int = 100) -> str:
    text = " ".join(text.split())
    return text if len(text) <= length else text[:length - 3] + "..."
