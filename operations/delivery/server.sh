#!/bin/sh
# Compares the files on the server with those in Git: sh delivery/server.sh
# "sh delivery/server.sh apply" makes the server look like Git.
set -eu
same=yes
compare() { # our file, and its place on the server
	ssh server "cat aimee/$2" < /dev/null 2> /dev/null | diff -u --label "on the server: $2" --label "in Git: $1" - "$1" || same=no
}
compare public.yaml compose.yaml
compare public.env .env
compare front/Caddyfile front/Caddyfile
compare delivery/receive.sh receive.sh
compare operations/care.sh care.sh
test "$same" = no || { echo "The server is as described."; exit 0; }
test "${1:-}" = apply || exit 1

scp -q public.yaml server:aimee/compose.yaml
scp -q public.env server:aimee/.env
scp -q front/Caddyfile server:aimee/front/Caddyfile
scp -q delivery/receive.sh server:aimee/receive.sh
scp -q operations/care.sh server:aimee/care.sh
ssh server "podman image exists localhost/aimee:live || podman tag localhost/aimee localhost/aimee:live" # only the first time
ssh server "cd aimee && podman compose up -d && podman exec aimee_front_1 caddy reload --config /etc/caddy/Caddyfile"
