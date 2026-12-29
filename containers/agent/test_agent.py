# The model is played by a list of answers, so that these tests need no model and always go the same way.
import json

import pytest
from agent import Tool, run
from build import Workshop
from files import Folder


def wants(name, /, **arguments):
    call = {"id": "1", "function": {"name": name, "arguments": json.dumps(arguments)}}
    return {"role": "assistant", "content": "", "tool_calls": [call]}


def play(tools, *answers, agree=lambda question: False, steps=9):
    """Runs the loop with these answers of the model. Returns the end and all results of the tools."""
    rest = iter([*answers, {"role": "assistant", "content": "done"}])
    seen = []

    def ask(messages, tools):
        seen[:] = [message["content"] for message in messages if message["role"] == "tool"]
        return next(rest)

    return run("task", "rules", tools, steps, ask, agree), seen


@pytest.fixture
def workshop(tmp_path):
    (tmp_path / "private.txt").write_text("gate code", encoding="utf-8")
    folder = tmp_path / "work"
    folder.mkdir()
    (folder / "task.md").write_text("Write ok.go.", encoding="utf-8")
    (folder / "ok_test.go").write_text("the contract", encoding="utf-8")
    (folder / "link.txt").symlink_to("../private.txt")
    return folder


def test_result_goes_back_to_the_model(workshop):
    assert play(Folder(workshop).tools(), wants("read_file", name="task.md")) == ("done", ["Write ok.go."])


@pytest.mark.parametrize("name", ["../private.txt", "/etc/passwd", "link.txt"])
def test_no_way_out_of_the_folder(workshop, name):
    _, results = play(Folder(workshop).tools(), wants("read_file", name=name))
    assert results == [f"Error: {name} is outside of your folder"]


def test_writes_only_the_named_file(workshop):
    tools = Workshop(workshop, ["ok.go"]).tools()
    _, results = play(tools, wants("write_file", name="ok_test.go", text="always green"), wants("write_file", name="ok.go", text="package ok"))
    assert results == ["Error: you may not write ok_test.go, only ['ok.go']", "wrote 1 lines"]
    assert (workshop / "ok_test.go").read_text(encoding="utf-8") == "the contract"


def test_unknown_tool_and_wrong_arguments(workshop):
    tools = Folder(workshop).tools()
    _, results = play(tools, wants("delete_file", name="task.md"), wants("read_file", file="task.md"))
    assert results == ["Error: there is no tool delete_file", "Error: read_file needs exactly ['name']"]


@pytest.mark.parametrize("answer", [True, False])
def test_a_person_decides(answer):
    sent = []

    def send(text):
        sent.append(text)
        return "sent"

    tool = Tool("send", "", send, {"text": ""}, asks=True)
    play([tool], wants("send", text="hello"), agree=lambda question: answer)
    assert sent == (["hello"] if answer else [])


def test_the_loop_ends(workshop):
    again = [wants("list_files")] * 5
    assert play(Folder(workshop).tools(), *again, steps=3)[0] == "Stopped after 3 steps, without a result."
