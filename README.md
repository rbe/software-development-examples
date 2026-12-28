# Art of Coding: the programs

All programs from the book "Art of Coding". Each chapter has a folder with its name. It holds what you have at the end of the chapter, so you can compare when your own version refuses to work. The text of the book shows the programs in pieces and explains them.

Most programs belong to Aimee, the memory for your notes that grows through the whole book. `collection/` holds the invented notes that the book searches.

| Folder | Chapter | How to start |
|---|---|---|
| [`first-program`](first-program) | Your first program | `python3 aimee.py`, `go run aimee.go`, or `rustc --edition 2024 aimee.rs` and then `./aimee` |
| [`building-blocks`](building-blocks) | The building blocks: variables, conditions and loops | `python3 aimee.py TEXT...` or `python3 aimee.py`, `python3 saving.py`, `go run saving.go`, or `rustc --edition 2024 saving.rs` and then `./saving` |
| [`functions-and-lists`](functions-and-lists) | Functions, lists and maps | `python3 aimee.py add TEXT...`, `list`, `find WORD` or `words`; `python3 show.py`, `shorten.py`, `scope.py`, `boxes.py`, `drinks.py`; `go run drinks.go`; `rustc --edition 2024 drinks.rs` and then `./drinks` |

## Test them

`python3 test.py` runs the programs of all chapters and compares the results with the book. `python3 test.py first-program` tests one chapter. A chapter is skipped if you do not have its language yet. GitHub runs the tests on Linux, macOS and Windows after every change.

The programs come from the repository of the book. To change one, change it there.
