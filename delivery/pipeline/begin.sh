# Starts the Git server, makes the account "you" with a new password, and gives the server its runner.
set -eu
cd "$(dirname "$0")/.."
podman compose -f pipeline/compose.yaml up -d git
curl --silent --show-error --fail --retry 20 --retry-all-errors --output /dev/null http://127.0.0.1:3000/api/healthz
podman exec pipeline_git_1 gitea admin user create --username you --email you@aimee.test --random-password --must-change-password=false
RUNNER_TOKEN=$(podman exec pipeline_git_1 gitea actions generate-runner-token)
export RUNNER_TOKEN
podman compose -f pipeline/compose.yaml up -d runner
