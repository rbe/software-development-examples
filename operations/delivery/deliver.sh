#!/bin/sh
# Brings the image of the last commit to the server and switches over: sh delivery/deliver.sh
# AIMEE_NAME is the name of the server, DELIVERY_KEY the private key of the pipeline.
set -eu
id=$(git rev-parse --short=12 HEAD)
eval "$(ssh-agent)" > /dev/null # keeps the key in memory, so that it is never in a file
trap 'ssh-agent -k > /dev/null' EXIT
printf '%s\n' "$DELIVERY_KEY" | ssh-add -q -

server() {
	ssh -F none -o BatchMode=yes -o UserKnownHostsFile=delivery/known_hosts "aimee@$AIMEE_NAME" "$@"
}

podman save "localhost/aimee:$id" | server load
server release "$id"

# The proof comes from outside: is it really this version that visitors reach?
answer=$(curl --silent --show-error --fail --retry 5 --retry-all-errors "https://$AIMEE_NAME/health")
echo "$answer"
case $answer in *"$id"*) ;; *) echo "Visitors reach another version."; exit 1 ;; esac
