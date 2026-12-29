#!/bin/sh
# Runs on your own computer, not on the server, and fetches what must survive it:
# sh operations/fetch.sh night (once a day), sh operations/fetch.sh deleted (every few minutes)
set -eu
umask 077
mkdir -p backups logs

# The list only grows here, even if the server has lost its own.
deleted() {
	ssh server-night deleted > backups/deleted.new
	touch backups/deleted
	sort -u -o backups/deleted backups/deleted backups/deleted.new
	rm backups/deleted.new
}

case ${1:-} in
deleted) deleted ;;
night)
	today=$(date +%F)
	ssh server-night copy > backups/new.db
	deleted

	# The proof: this copy can be used, and what was deleted can be taken out of it.
	cp backups/new.db backups/trial.db
	AIMEE_DB=backups/trial.db bin/aimeed forget < backups/deleted
	rm backups/trial.db
	mv backups/new.db "backups/aimee-$today.db"

	ssh server-night log >> "logs/$today.log"
	ssh server-night tidy

	# The deadlines of docs/deleting.md
	find backups -name 'aimee-*.db' -mtime +29 -exec rm {} +
	find logs -name '*.log' -mtime +13 -exec rm {} + ;;
*) echo "I know only night and deleted."; exit 2 ;;
esac
