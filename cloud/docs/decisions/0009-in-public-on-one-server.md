# 9. In public, on one rented server

Date: 2026-12-29. Status: accepted.

## Context

Aimee is to be reached on the road. A provider can run nearly everything for us: servers, databases, functions. Each of these costs money or freedom.

## Decision

- One rented Linux server runs the image of `aimeed`. In front of it, Caddy brings TLS and fetches the certificates by itself.
- Only ports 80 and 443 are open to everybody, and `aimeed` has no port of its own on the server.
- The account `aimee` runs the containers and is no administrator.
- The database stays SQLite in a volume. In our estimate, a managed database would cost more than everything else together, and one `aimeed` carries far more than our visitors ask for.
- Nothing depends on one provider. What we need is Linux, SSH and a public address.
- The rehearsal on our own computer comes first. It costs nothing and uses the same commands.

## Consequences

- We update the system of the server, and we make the backups.
- While the server restarts, Aimee is away.
- A second server means a database server first.
- Only the invented collection is in public. Private notes wait until backups and alarms are there.
