#!/bin/sh
# Brings a copy back to the server, without the notes that were deleted since: sh operations/restore.sh backups/aimee-DAY.db
set -eu
umask 077
test -f "$1"
cp "$1" backups/ready.db
AIMEE_DB=backups/ready.db bin/aimeed forget < backups/deleted # here, so that the server never sees those notes
ssh server sh aimee/care.sh restore < backups/ready.db
rm backups/ready.db
