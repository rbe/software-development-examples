# Is this file correct?

File reviewed: memory.go (read only, no other file used, no internet).

Short answer: it compiles as far as I can tell by reading, and the logic is mostly coherent. I could not verify it against the `store` and `query` packages, which were not read, so the points below are about what this file shows on its own.

Points to check:

1. `Get` (line 36-44) returns `store.Note{}, nil` for a missing name. If `store.Reader` promises an error for a missing note (for example `fs.ErrNotExist`, as `insert` uses `fs.ErrExist` for conflicts), this is a bug. Check the contract in `store`.
2. `insert` (line 90-102): when `added` is false and the existing entry was also not added by `Add`, the new content silently overwrites the old one. That is consistent with `Put` acting as a sync from files, but it is worth confirming it is intended.
3. `insert` line 94-97: if `old.note == note` with `added` false, the function returns nil without updating `counts` or `added`. If the counts could differ for identical text, they would stay stale. Probably harmless, but it is an edge case.
4. `Matches` (line 47-66) runs two loops over `s.notes`. The word counts are computed from `e.counts`, while the match test uses the note text rebuilt with `query.NewNote`. Those two views can disagree if `counts` is not derived from the same text. Check how `document.Counts` is built.
5. `shares` (line 68-78) uses `max`, which needs Go 1.21 or later. Confirm the module's `go` directive.
6. `Delete` (line 105-110) does nothing for a missing name and returns nil. That is fine unless `store.Writer` expects `fs.ErrNotExist`.
7. The compile-time checks at line 26-30 are good. Keep them.

Nothing here is clearly wrong beyond items 1 and 4, which depend on the `store` and `query` contracts.
