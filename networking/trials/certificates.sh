# Makes a practice authority and a certificate for localhost, both for 30 days.
# More options for the second one may follow: sh trials/certificates.sh -not_after 20261201000000Z
set -e
openssl req -x509 -newkey ec -pkeyopt ec_paramgen_curve:P-256 -noenc -days 30 \
    -subj "/CN=Practice authority" -addext keyUsage=critical,keyCertSign \
    -keyout ca.key -out ca.pem
openssl req -x509 -newkey ec -pkeyopt ec_paramgen_curve:P-256 -noenc -days 30 \
    -subj "/CN=localhost" -addext subjectAltName=DNS:localhost \
    -addext basicConstraints=critical,CA:FALSE \
    -CA ca.pem -CAkey ca.key -keyout server.key -out server.pem "$@"
