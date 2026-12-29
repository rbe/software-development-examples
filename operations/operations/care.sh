#!/bin/sh
# Lies on the server, in the folder aimee, beside receive.sh. Two keys start it, each with one word that they
# cannot change: "numbers" for the alarm, and "night" for the computer that fetches the copies.
set -eu
cd "$(dirname "$0")"
umask 077
exec 9> receive.lock
word=${1:-}
if [ "$word" = night ]; then
	word=${SSH_ORIGINAL_COMMAND:-}
	case $word in copy | deleted | log | tidy) ;; *) echo "I know only copy, deleted, log and tidy." >&2; exit 2 ;; esac
fi

aimeed() { podman exec -i aimee_aimee_1 /usr/local/bin/aimeed "$1"; }
data() { podman volume inspect --format '{{.Mountpoint}}' aimee_data; }

case $word in
numbers)
	aimeed numbers
	echo "# HELP aimee_disk_free_ratio Free part of the disk, 1 is all of it"
	df -Pk . | awk 'NR == 2 { print "aimee_disk_free_ratio " $4 / ($3 + $4) }' ;;
copy) aimeed copy ;;
deleted) aimeed deleted ;;
log) # what the versions before this one have written, then this one
	cat old.log 2> /dev/null || true
	podman logs aimee_aimee_1 2>&1 ;;
tidy) # only after the copy and the log have arrived
	flock -w 120 9
	: > old.log
	for container in aimee_aimee_1 aimee_front_1; do
		: > "$(podman inspect --format '{{.HostConfig.LogConfig.Path}}' "$container")"
	done
	podman unshare sh -c 'if [ -d "$1/failed" ]; then find "$1/failed" -type f -mtime +6 -delete; fi' - "$(data)"
	find . -maxdepth 1 -name before.tar -mtime +6 -delete # one is there only after a delivery that went wrong
	keep=$(podman image inspect --format '{{.Id}}' localhost/aimee:live localhost/aimee:before 2> /dev/null || true)
	for image in $(podman images --no-trunc --quiet localhost/aimee | sort -u); do
		case $keep in *"${image#sha256:}"*) ;; *) podman rmi --force "$image" > /dev/null ;; esac
	done ;;
restore) # only with your own key: the database comes from the standard input
	flock -w 120 9
	podman volume exists aimee_data || podman compose up -d > /dev/null 2>&1 9>&- # a new server
	podman stop aimee_aimee_1 > /dev/null 2>&1
	podman unshare sh -c 'mkdir -p "$1/failed" && for file in "$1"/aimee.db*; do test ! -e "$file" || mv "$file" "$1/failed"; done
		cat > "$1/aimee.db" && chown --reference="$1" "$1/aimee.db"' - "$(data)"
	podman start aimee_aimee_1 > /dev/null 9>&-
	for second in 1 2 3 4 5 6 7 8 9 10 11 12 13 14 15; do
		sleep 1
		aimeed health 2> /dev/null < /dev/null && exit 0
	done
	exit 1 ;;
*) echo "I know numbers, night and restore." >&2; exit 2 ;;
esac
