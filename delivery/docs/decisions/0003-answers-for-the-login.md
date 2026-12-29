# 3. The login gets an answer and no password hash

Date: 2026-12-29. Status: accepted.

## Context

`web` asked the store for a user and got the hash of the password too, on every page. It needs the hash nowhere except at the login, and there only for a yes or no.

## Decision

The store answers `UserByPassword(name, password)`. The hash never leaves it. A wrong name and a wrong password give the same answer.

## Consequences

- A mistake in a page cannot show a hash, because the page has none.
- The store now does the slow calculation, and every other place for users has to call `login.Check` too.
- `web` cannot find out whether a name exists. A page "Forgot your password?" would need a new question.
