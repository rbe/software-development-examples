# 6. Vectors stand beside the notes

Date: 2026-12-29. Status: accepted.

## Context

The search by meaning needs a model, and a vector for every piece of a note. The tools for such models come from the world of Python. There are databases made for vectors.

## Decision

- A program of its own, `embed/service.py`, turns texts into vectors. It keeps nothing. `aimeed` works without it, but then knows only words.
- The vectors stand in a table of the database that we have. A foreign key deletes them together with their note.
- Each search reads the vectors of one owner and compares all of them, in Rust. No copy of them stays in memory.
- The search page begins with `both`. In our measurements, it put a right note first a little less often than `meaning`, but more of the right notes were among the first five.

## Consequences

- A deletion is one statement in one place.
- The time grows with the number of notes. With 3,000 of them, a search takes a tenth of a second. Somebody with 100,000 needs a vector index.
- Every new model means calculating all vectors again.
- The three programs have to be started, watched and updated.
