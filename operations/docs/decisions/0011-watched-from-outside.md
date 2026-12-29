# 11. Watched from outside, copied from outside

Date: 2026-12-29. Status: accepted.

## Context

Aimee has to report by itself when something is wrong. Copies must survive the server, and still not keep a deleted note forever.

## Decision

- `aimee-alarm` runs on another computer and visits Aimee as everybody does. It fetches the numbers through SSH, with a key that can do nothing else. No address with numbers is open on the Internet.
- The numbers have the text format of Prometheus, so that a real collector can take over. We write the few lines ourselves and need no library.
- Copies are fetched, not sent: the server has no key for the computer that keeps them.
- Each note has a random number. The numbers of deleted notes are kept outside the server, and are taken out of a copy before it is used. The copies themselves are never changed, because they also protect against deleting by mistake. They live for 30 days.
- The number says nothing about the note. A hash of its name could be guessed.
- `ctx` goes through `core`, so that a trace reaches every service and `aimeed` can stop in the middle of a calculation.

## Consequences

- A note that was deleted and brought back gets a new number. If a copy from before that is restored, the note is missing.
- Copies from before migration 7 know no numbers. Delete them.
- After a restore, everybody has to log in again, and the passwords are those of the copy.
- What happened between the last copy and the fault is lost, up to a day.
