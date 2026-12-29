# 4. Two devices exchange files, not databases

Date: 2026-12-29. Status: accepted.

## Context

Notes are written on several devices, and some of them have no network for a while. The database of `aimeed` is made from the folder of notes and can be made again. Its users and sessions belong to one device.

## Decision

A program of its own, `aimee-sync`, keeps the folders of notes alike. The rules are in the package `sync`, which knows neither files nor HTTP. It imports nothing from the core, and the core does not know it. `aimeed` sees a note from another device as a new file.

## Consequences

- `aimeed` works without `aimee-sync`, and the other way round.
- Every device can write at any time. For a while, two devices may show different texts, and somebody has to join two conflicting notes by hand.
- A note that was added in the browser is only in the database. It stays on its device.
- A deletion travels too. The exchange is no backup.
