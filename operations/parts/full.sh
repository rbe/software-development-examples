#!/bin/sh
# Plays Wiebke's month in a minute: bin/aimeed on a disk of 3 MB, and a copy every "night". Linux only:
# podman unshare unshare --mount sh parts/full.sh
set -eu
unset AIMEE_ADDRESS # perhaps left over from the alarm
mkdir -p small
mount -t tmpfs -o size=3m tmpfs small # only this script sees the small disk
export AIMEE_DB=small/aimee.db AIMEE_NOTES=collection AIMEE_PORT=8090 AIMEE_NUMBERS_PORT=8091
echo "correct horse battery staple" | bin/aimeed user wiebke
bin/aimeed 2> bin/full.log &
trap 'kill $!' EXIT
sleep 2
address=http://127.0.0.1:8090
curl -s -c small.cookies -d name=wiebke --data-urlencode "password=correct horse battery staple" $address/login
night=0
while [ $night -lt 200 ]; do
	night=$((night + 1))
	bin/aimeed copy > /dev/null 2>&1 || true
	status=$(curl -s -o /dev/null -w '%{http_code}' -b small.cookies -d title="Night $night" -d text=quiet $address/new)
	[ "$status" = 303 ] || { echo "night $night: a new note gets the status $status"; break; }
done
echo "health: $(curl -s $address/health)"
echo "search: $(curl -s -o /dev/null -w '%{http_code}' -b small.cookies "$address/search?q=terrace")"
df -h small | tail -1
ls small | head -4
bin/aimeed numbers | grep requests_total
grep ERROR bin/full.log
