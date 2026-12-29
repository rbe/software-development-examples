# How long Aimee keeps what

This is no legal advice. Whoever keeps the notes of other people for an office or a club has to give reasons for each period.

| What | Where | Until | What deletes it |
|---|---|---|---|
| a note, its words and vectors | database on the server | its owner deletes it | `aimeed`, at once, in the bytes of the file too |
| the last deleted note, for undo | memory of `aimeed` | logout, at most an hour | `web/undo.go` |
| sessions | database | 7 days, or the logout | `aimeed`, at the next login |
| known browsers | database | one year | the same |
| questions per day, only numbers | database | no end: nobody stands in it | |
| all notes, in a nightly copy | `backups/` on your computer | 30 days | `operations/fetch.sh` |
| all notes, before a delivery | `before.tar` on the server | the new version is well, otherwise 7 days | `delivery/receive.sh`, `operations/care.sh` |
| the database of a failed version, or from before a restore | `failed/` in the volume | 7 days | `operations/care.sh` |
| the log: routes, times, names of files that could not be read | server, then `logs/` on your computer | one day, then 14 days | `operations/fetch.sh` |
| random numbers of deleted notes | database, `backups/deleted` | no end: they lead nowhere | |
| what the alarm saw: times, "good" or a problem | `looks.tsv` | no end: nobody stands in it | |

So a deleted note is gone from everywhere after 30 days, if the nightly job runs. The alarm says if it does not.

Once in three months, look at `ls backups logs`: the oldest file is at the top of each list. If something is older than this table allows, the table is a wish.

Not reached: copies that somebody made by hand, other devices with `aimee-sync` until their next exchange, and a rented model, whose provider has periods of its own.
