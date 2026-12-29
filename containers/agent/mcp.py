# A small client for the Model Context Protocol, version 2026-07-28, over standard input and output.
import json
import subprocess

from agent import Tool

META = {
    "io.modelcontextprotocol/protocolVersion": "2026-07-28",
    "io.modelcontextprotocol/clientCapabilities": {},
    "io.modelcontextprotocol/clientInfo": {"name": "small-agent", "version": "1"},
}


class Server:
    """A program that offers tools. It runs until close."""

    def __init__(self, command: list[str]):
        self.process = subprocess.Popen(command, stdin=subprocess.PIPE, stdout=subprocess.PIPE, encoding="utf-8")
        self.number = 0

    def request(self, method: str, **params) -> dict:
        self.number += 1
        message = {"jsonrpc": "2.0", "id": self.number, "method": method, "params": {**params, "_meta": META}}
        self.process.stdin.write(json.dumps(message) + "\n")
        self.process.stdin.flush()
        for line in self.process.stdout:
            answer = json.loads(line)
            if answer.get("id") == self.number:  # everything else is a notification
                if "error" in answer:
                    raise ValueError(answer["error"]["message"])
                return answer["result"]
        raise OSError("the server has ended")

    def tools(self) -> list[Tool]:
        """What the server offers, in the form that the loop knows. Only parameters that are texts."""
        return [
            Tool(tool["name"], tool["description"], self.caller(tool["name"]),
                 {name: value["description"] for name, value in tool["inputSchema"]["properties"].items()})
            for tool in self.request("tools/list")["tools"]
        ]

    def caller(self, name: str):
        def call(**arguments: str) -> str:
            result = self.request("tools/call", name=name, arguments=arguments)
            text = "\n".join(part["text"] for part in result["content"] if part["type"] == "text")
            return "Error: " + text if result.get("isError") else text
        return call

    def close(self) -> None:
        self.process.stdin.close()  # the sign for the server to end
        self.process.wait(timeout=5)
