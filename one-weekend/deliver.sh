# sh deliver.sh: tests, builds, tries out and delivers the last commit. sh deliver.sh ID: goes back to a commit that is
# still on the server. Needs BREAD_NAME, the name of the server on the Internet, and an entry "server" for SSH.
set -eu
# The night in which the clocks change: this line is on the page only if minutes and time zone are right.
question="/?ready=2027-03-28T08:00" answer="Friday, 26 March, 21:25"

if [ -n "${1:-}" ]; then
	id=$1
else
	test -z "$(git status --porcelain)" || { echo "There are changes without a commit."; exit 1; }
	id=$(git rev-parse --short=12 HEAD)
	go vet .
	go test .
	podman build -t "localhost/bread:$id" .
	podman run -d --name bread-trial -p 127.0.0.1:8086:8085 "localhost/bread:$id"
	trap 'podman logs --tail 1 bread-trial; podman rm -f bread-trial > /dev/null' EXIT
	curl --silent --retry 5 --retry-all-errors "http://127.0.0.1:8086$question" | grep "$answer"
	podman save "localhost/bread:$id" | ssh server podman load
fi

printf 'BREAD_NAME=%s\nBREAD_VERSION=%s\n' "$BREAD_NAME" "$id" |
	ssh server "cd bread && cat > .env && podman compose up -d bread front"
# The proof comes from outside.
curl ${BREAD_CURL:-} --silent --show-error --retry 5 --retry-all-errors "https://$BREAD_NAME$question" | grep "$answer"
echo "$id is what visitors get"
