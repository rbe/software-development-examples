# Art of Coding: the programs

All programs from the book "Art of Coding", in Python, Go and Rust. Each chapter has a folder with its name. The files are the same as in the book, so you can compare them when your own version refuses to work.

| Folder | Chapter | What the programs do |
|---|---|---|
| [`first-program`](first-program) | Your first program | Aimee takes one note and adds it to `notes.txt` |

## Run them

Go into the folder of the chapter first.

| Language | Command |
|---|---|
| Python | `python3 aimee.py` |
| Go | `go run aimee.go` |
| Rust | `rustc --edition 2024 aimee.rs`, then `./aimee` (Windows: `.\aimee.exe`) |

## Test them

`python3 test.py` runs all programs with a note, with an empty note and without input, and compares the results with the book. It needs Python, Go and Rust. GitHub does the same on Linux, macOS and Windows after every change.

The programs are written from the text of the book. To change one, change the chapter first.
