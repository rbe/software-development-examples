#!/bin/sh
# Builds the image of the last commit and tries it out once: sh delivery/image.sh
set -eu
test -z "$(git status --porcelain)" || { echo "There are changes without a commit."; exit 1; }
id=$(git rev-parse --short=12 HEAD)
image=localhost/aimee:$id
podman build ${AIMEE_BUILD_OPTIONS:-} --build-arg VERSION="$id" -t "$image" .

# The trial: an empty database, one user, the invented notes
trial=aimee-trial-$id
echo "only for this one trial" | podman run --rm -i -v "$trial:/data" "$image" user trial
podman run -d --rm --name "$trial" -v "$trial:/data" -v ./collection:/notes:ro "$image"
trap 'podman logs "$trial"; podman stop "$trial"; podman volume rm "$trial"' EXIT
for second in 1 2 3 4 5 6 7 8 9 10; do
	sleep 1
	podman exec "$trial" /usr/local/bin/aimeed health && exit 0
done
exit 1
