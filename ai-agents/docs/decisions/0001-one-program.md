# 1. One program instead of several services

Date: 2026-12-29. Status: accepted.

## Context

Aimee has pages, an interface for programs, a search and a database. One person looks after it, on one computer. A few people use it.

## Decision

We build all of it into one program, `aimeed`, and separate the parts by packages.

## Consequences

- One thing to start, to watch and to update. A search is a function call and cannot get lost on the way.
- All parts stop and start together. A fault that ends the program ends all of it.
- All parts in the program share a language, Go. A part in Python needs a program of its own.
- We look at this again when one part needs other hardware than the rest, or when somebody else looks after it.
