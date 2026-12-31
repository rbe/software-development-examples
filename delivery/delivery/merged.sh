#!/bin/sh
# Makes what main would be after the merge, without touching any branch: sh delivery/merged.sh [MAIN]
# By hand, "git switch -" leads back to your branch afterwards.
set -eu
git checkout --quiet --detach
git -c user.name=trial -c user.email=trial@aimee.test merge --no-edit "${1:-origin/main}"
