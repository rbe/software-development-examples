# Tells the Git server once that this runner is there, then waits for work.
test -f .runner || gitea-runner register --no-interactive --instance http://git:3000 --name practice \
	--labels aimee:host --token "$RUNNER_TOKEN" --config /runner.yaml
unset RUNNER_TOKEN # a job must not find it
exec gitea-runner daemon --config /runner.yaml
