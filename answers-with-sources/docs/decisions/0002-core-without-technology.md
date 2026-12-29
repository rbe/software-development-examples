# 2. A core that knows neither database nor web

Date: 2026-12-29. Status: accepted.

## Context

The rules for notes lay in several places: titles were checked in `api` and in `web`, dates and file names were made in the stores, and the query language held SQL. Another kind of search, a second device and an AI model are planned.

## Decision

Package `core` holds everything that Aimee does with notes. It imports only `document`, `query` and the standard library, and nothing about networks, pages or databases. What it needs from outside is the interface `core.Notes`. A test checks the imports.

## Consequences

- Rules are tested without a database, and a second store needs no rules of its own.
- Every new ability needs a method in the core, even one that only passes a question on, such as `Get`.
- The search takes the way that the interface allows. Something that only SQLite can do needs a new question in `core.Notes`.
- The people who log in are not part of the core. They are in `login`.
