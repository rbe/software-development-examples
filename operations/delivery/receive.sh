#!/bin/sh
# Lies on the server, in the folder aimee. The key of the pipeline can start this and nothing else:
# load (an image from the standard input), release ID, back
set -eu
cd "$(dirname "$0")"
umask 077 # before.tar holds all notes
exec 9> receive.lock
flock -w 120 9 || { echo "Another delivery is still running."; exit 1; }

# Makes $1 the live image and waits until it is well.
start() {
	podman tag "$1" localhost/aimee:live
	podman compose up -d --force-recreate --no-deps aimee > /dev/null 2>&1 9>&- # the container must not keep the lock
	for second in 1 2 3 4 5 6 7 8 9 10 11 12 13 14 15; do
		sleep 1
		podman exec aimee_aimee_1 /usr/local/bin/aimeed health 2> /dev/null && return
	done
	return 1
}

# Switches from the live image to $1. If that one does not get well, everything is as before.
switch() {
	new=$(podman image inspect --format '{{.Id}}' "$1")
	old=$(podman image inspect --format '{{.Id}}' localhost/aimee:live)
	test "$new" != "$old" || { echo "It is live already."; return; }

	data=$(podman volume inspect --format '{{.Mountpoint}}' aimee_data)
	podman stop aimee_aimee_1 > /dev/null 2>&1
	podman logs aimee_aimee_1 >> old.log 2>&1 # the log goes with its container
	podman unshare tar -C "$data" --exclude=./failed -cf before.tar .
	if start "$new"; then
		podman tag "$old" localhost/aimee:before
		rm before.tar # it has done its work, and it holds all notes
		return
	fi
	echo "It does not get well. Its last words:"
	podman logs --tail 3 aimee_aimee_1 2>&1
	podman stop aimee_aimee_1 > /dev/null 2>&1
	podman logs aimee_aimee_1 >> old.log 2>&1
	podman unshare sh -c 'mkdir -p "$1/failed" && mv "$1"/aimee.db* "$1/failed" && tar -C "$1" -xf before.tar' - "$data"
	echo "Back to the version from before:"
	start "$old" && rm before.tar
	return 1
}

set -f # no * from outside
set -- ${SSH_ORIGINAL_COMMAND:-$@}
case ${1:-} in
load) podman load --quiet ;;
release)
	case ${2:-} in "" | *[!0-9a-f]*) echo "This is no version."; exit 2 ;; esac
	switch "localhost/aimee:$2"
	echo "$(date -u +%FT%TZ) release $2" >> releases ;;
back)
	switch localhost/aimee:before
	echo "$(date -u +%FT%TZ) back" >> releases ;;
*) echo "I know only load, release ID and back."; exit 2 ;;
esac
