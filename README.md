# Art of Coding: the programs

All programs from the book "Art of Coding". Each chapter has a folder with its name. It holds what you have at the end of the chapter, so you can compare when your own version refuses to work. The text of the book shows the programs in pieces and explains them.

Most programs belong to Aimee, the memory for your notes that grows through the whole book. `collection/` holds the invented notes that the book searches.

| Folder | Chapter | How to start |
|---|---|---|
| [`first-program`](first-program) | Your first program | `python3 aimee.py`, `go run aimee.go`, or `rustc --edition 2024 aimee.rs` and then `./aimee` |
| [`building-blocks`](building-blocks) | The building blocks: variables, conditions and loops | `python3 aimee.py TEXT...` or `python3 aimee.py`, `python3 saving.py`, `go run saving.go`, or `rustc --edition 2024 saving.rs` and then `./saving` |
| [`functions-and-lists`](functions-and-lists) | Functions, lists and maps | `python3 aimee.py add TEXT...`, `list`, `find WORD` or `words`; `python3 show.py`, `shorten.py`, `scope.py`, `boxes.py`, `drinks.py`; `go run drinks.go`; `rustc --edition 2024 drinks.rs` and then `./drinks` |
| [`ai-as-tutor`](ai-as-tutor) | AI as your tutor | `python3 aimee.py` as before; `python3 tasks.py`, which fails on purpose; `python3 shorten.py`; `go run shorten.go`; `rustc --edition 2024 shorten.rs` and then `./shorten` |
| [`numbers-and-text`](numbers-and-text) | Numbers and text in the machine | `python3 aimee.py add TEXT...`, `list`, `find WORD` or `words`; `python3 look.py WORD...`, `guests.py`; `cc days.c -o days` and then `./days 25`, the same with `grows.c`; `go run days.go 25`; `rustc --edition 2024 days.rs` and then `./days 25`, the same with `days_checked.rs` |
| [`files-and-errors`](files-and-errors) | Files and errors: what can go wrong | `python3 aimee.py --notes ../collection find terrace`, and the same with `list`, `words` or `add TEXT...`; `python3 move.py`; `python3 change_all.py FOLDER OLD NEW`; `python3 change.py OLD NEW`, which can lose `notes.txt` on purpose; `python3 ask.py`; `python3 title.py FILE...`; `go run title.go FILE...`; `rustc --edition 2024 title.rs` and then `./title FILE...` |
| [`memory`](memory) | Memory: where the data lives | `cc splitter/split.c -o splitter/split-c` and then `./splitter/split-c < NOTE`; `rustc --edition 2024 splitter/split.rs -o splitter/split` and then `./splitter/split < NOTE`; `python3 words.py < NOTE`; `cc NAME.c -o NAME` and then `./NAME`, better with `-g -fsanitize=address,undefined`; `rustc --edition 2024 NAME.rs`, which refuses the faulty ones; `go run NAME.go`; `python3 aimee.py` as in the last chapter |
| [`data-structures`](data-structures) | Data structures: arrays, lists, hash tables, trees, graphs | `python3 aimee.py --notes ../collection search terrace`; `python3 slow.py`; `python3 compare.py`; `python3 lists.py`; `python3 lookup.py`; `python3 chain.py`; `python3 buckets.py`; `python3 tree.py FOLDER`; `python3 garden.py`; `go run fields.go`; `go run bounds.go`, which stops with an error on purpose; `rustc --edition 2024 bounds.rs` and then `./bounds` |
| [`types`](types) | Types: find mistakes before the program runs | `mypy --strict aimee.py`; `python3 aimee.py --notes ../collection search terrace`; `python3 poster.py`; `rustc --edition 2024 entry.rs` and then `./entry`, likewise `largest.rs`, `label.rs`, `page.rs`, `parcel.rs`, `typo.rs`; `go run label.go`; `go run kind.go`; `python3 typo.py Bins`; `go run typo.go Bins`. Wrong on purpose: `poster_typed.py`, `poster.rs`, `weak.c`, `infer.rs`, `null.go`, `null.rs`, `first.py`, `label.py` |
| [`algorithms`](algorithms) | Algorithms: ways to a result, and their price | `python3 aimee.py --notes ../collection search the terrace`; `python3 twice.py`; `python3 search.py`; `python3 sorting.py`; `python3 stamps.py`; `python3 tour.py`; `python3 regulars_fast.py`; `go run search.go`; `rustc --edition 2024 -O search.rs` and then `./search` |
| [`styles`](styles) | Programming styles: imperative, object-oriented, functional | `python3 aimee.py --notes ../collection search the terrace`; with the folder `collection` beside the programs: `python3 imperative.py the terrace`, and the same with `procedural.py`, `objects.py`, `functional.py`, `go run search.go` and, after `rustc --edition 2024 search.rs`, `./search`; `python3 messages.py`; `python3 top.py`; `python3 borders.py`; `python3 flat.py`; `python3 flat_functional.py` |
| [`declarative`](declarative) | Declarative and logic programming: say what you want | Start with `swipl related.pl`, `sqlite3 :memory: ".read related.sql"` and `python3 related.py` |
| [`first-tests`](first-tests) | Testing: tests that prove something | With the folder `collection` beside the programs: `python3 -m pytest` and `python3 faults.py`; in the folder `toys`: `python3 -m pytest`, `go test fee.go fee_test.go`, or `rustc --edition 2024 --test fee.rs` and then `./fee` |

## Test them

`python3 test.py` runs the programs of all chapters and compares the results with the book. `python3 test.py first-program` tests one chapter. A chapter is skipped if you do not have its language yet. GitHub runs the tests on Linux, macOS and Windows after every change.

The programs come from the repository of the book. To change one, change it there.
