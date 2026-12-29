# 8. One container for each program

Date: 2026-12-29. Status: accepted.

## Context

Aimee needs four programs in three languages, and each of them was installed by hand. On another computer, one of them was always too old.

## Decision

- Each program gets a container of its own: `aimeed`, the service for vectors, and two servers for models. `compose.yaml` starts them together.
- The image of `aimeed` holds only the finished program. Compilers stay in the stages that build it.
- SQLite is a library in `aimeed` and no program of its own, so it gets no container. Its file is in a volume.
- Models, notes, settings and keys are not in an image. Models and notes come in as folders for reading only.
- `aimeed` listens only on this computer unless `AIMEE_LISTEN` says otherwise. The image says so, because a container has a network of its own.

## Consequences

- Another computer needs Podman or Docker and nothing else.
- An image does not update itself. Somebody has to build it again when Go, Python or Ubuntu repair a hole.
- Two containers of `aimeed` at the same time need a database server in place of the file.
