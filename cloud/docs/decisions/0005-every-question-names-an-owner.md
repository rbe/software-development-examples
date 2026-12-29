# 5. Every question names an owner

Date: 2026-12-29. Status: accepted.

## Context

Everybody who could log in read, changed and deleted all notes. Several people are going to use one Aimee.

## Decision

Every note without a file belongs to the user who added it. The folder of notes belongs to one user, `AIMEE_OWNER`. Each method of `core.Notes` and `core.Aimee` takes the owner as its first value, and the condition stands in the database query itself. A note of somebody else gets the same answer as a note that does not exist. Names, numbers and scores are per owner.

## Consequences

- Code that forgets the owner does not compile. Code that names the wrong one does, so a new door needs a test with two users.
- Two users may have notes with the same name.
- Nobody can share a note. That would need a second kind of right, and a new decision.
- `aimee-sync` exchanges the folder, so all its devices belong to one person. It stays without owners.
- Notes from before this decision go to the owner of the folder. Everybody could read them until then.
