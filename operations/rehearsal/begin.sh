# Starts the small cloud of the rehearsal and fetches the certificates of its practice authority.
set -eu
cd "$(dirname "$0")/.."
podman compose -f rehearsal/compose.yaml up -d
mkdir -p front/practice
cp rehearsal/authority.caddy front/practice/
podman cp rehearsal_authority_1:/test/certs/pebble.minica.pem front/practice/pebble.crt
curl --silent --show-error --fail --retry 10 --retry-connrefused --retry-all-errors --cacert front/practice/pebble.crt \
	--output rehearsal/root.crt https://127.0.0.1:15000/roots/0
for second in 1 2 3 4 5 6 7 8 9 10; do # until the server answers
	ssh-keyscan -p 2222 127.0.0.1 2> /dev/null | grep -q ssh && break
	sleep 1
done
echo "The server is open: ssh -p 2222 root@127.0.0.1"
