# What to do when the telephone rings

One paragraph for each rule in `cmd/aimee-alarm/rules.go`. Those marked **wake** come at any hour, the others between 8 and 20.

**Aimee does not answer (wake).** Visitors get nothing. Look: `ssh server podman ps`, then the last delivery in `aimee/releases`, then `ssh server podman logs --tail 20 aimee_aimee_1`. Act: if there was a delivery just before, `ssh server sh aimee/receive.sh back`. If the server does not answer either, look at the console of the provider. A new server: README, "Start again from nothing".

**Requests fail (wake).** Visitors get an error, perhaps only when they save. Look: `ssh server podman logs aimee_aimee_1 | grep ERROR`. Act: a full disk, see below. After a delivery: go back.

**A request failed.** The same, but once or twice. With few users, that can already be everybody who tried. Look in the same place, today.

**No numbers from the server.** Aimee answers, but we cannot see inside. Try `ssh server-numbers`.

**The disk is nearly full.** Soon nothing can be saved. Look: `ssh server df -h` and `ssh server du -sh .local/share/containers`. Act: `ssh server-night tidy`, after `sh operations/fetch.sh night`.

**The certificate ends.** Caddy should have renewed it a month before the end. Look: `ssh server podman logs aimee_front_1`. Usually port 80 or 443 is closed, or the name leads elsewhere.

**No fresh copy.** Run `sh operations/fetch.sh night` and read what it says.

**No more questions today.** Somebody asks a lot, or a program asks in a circle. Look: `ssh server-numbers | grep questions`. Raise the limit only if you know why.

**The alarm works.** Comes every morning. If it does not come, the alarm is broken: look at the computer on which `aimee-alarm` runs.
