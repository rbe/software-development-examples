# 10. Delivered by a pipeline, described in files

Date: 2026-12-29. Status: accepted.

## Context

Aimee was brought to the server by hand, with a dozen commands. Each of them can be forgotten.

## Decision

- Every change is tested by a pipeline. What is on `main` and passes is delivered at once.
- A pull request is tested in the state that `main` would have after the merge (added on 31 December 2026).
- The steps are scripts and targets of `make`. The file for the Git service only calls them, so that we can change the service.
- The image is built once, named after its commit, tried out, and this very image is delivered.
- The key of the pipeline can only load an image, switch over, and go back.
- The server is described by plain files in Git. We compare and copy them ourselves, with our own key, because whoever can change `compose.yaml` controls the account. OpenTofu would pay off when we order and change many things at a provider. We have one server.
- After a release that does not get well, the server goes back by itself and brings the database back too. `back` later keeps the database as it is.
- A change of the database is delivered alone and only adds.

## Consequences

- A delivery takes about a minute, and visitors wait a second or two while the versions change.
- A known hole stops a delivery, also one that others found overnight in a package that nobody has touched.
- Whoever may push to the repository can deliver. The account there needs a second factor.
- `before.tar` and the folder `failed` hold private notes and belong in the plan for deleting.
