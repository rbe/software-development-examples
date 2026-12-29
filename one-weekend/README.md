# bread

A page that says when each step of a bread begins, so that it is ready at a chosen time. It belongs to the chapter "One idea, one weekend".

- `sheet.txt`: what it is for, and what was left out. `tasks/`: the rules for the three parts.
- `go test .` tests everything, `go run .` serves the page on <http://127.0.0.1:8085>.
- `bread.txt` has the steps: minutes until the next one, and what to do.
- `sh deliver.sh` tests, builds, tries out and delivers the last commit. It needs Podman, curl, a server as in the chapter about the cloud with an entry `server` for SSH, and the variable `BREAD_NAME`. Before the first time, on your computer: `ssh server mkdir bread` and `scp -r compose.yaml front server:bread/`.
- `notes/` holds some invented notes about the book, for Aimee.

For the practice server from the folder `aimee`, which knows only the name `aimee.test`, and on which Aimee must not be running:

    cp -r ../aimee/front/practice front/
    export BREAD_NAME=aimee.test
    export BREAD_CURL="--connect-to aimee.test:443:127.0.0.1:8443 --cacert ../aimee/rehearsal/root.crt"

`front/practice` belongs to the practice only. Do not copy it to a real server.
