#!/usr/bin/env bash
# Run in the private release directory before the first initialization.
set -euo pipefail
umask 077
test -f bao.hcl && test -f compose.yml || exit 2
test ! -L tls
[[ ! -L tls/key.pem && ! -L tls/cert.pem ]] || exit 2
mkdir -p -m 700 tls
test -O tls
exec 9<tls
flock -n 9
if [[ ! -e tls/key.pem && ! -e tls/cert.pem ]]; then
    openssl req -x509 -newkey ec -pkeyopt ec_paramgen_curve:P-256 -nodes \
        -subj /CN=localhost -addext subjectAltName=IP:127.0.0.1 \
        -keyout tls/key.pem -out tls/cert.pem -days 90
fi
for file in tls/key.pem tls/cert.pem; do
    [[ -f $file && ! -L $file && -O $file ]] || exit 2
done
openssl x509 -checkend 604800 -noout -in tls/cert.pem
openssl verify -CAfile tls/cert.pem -verify_ip 127.0.0.1 tls/cert.pem
public=$(openssl pkey -in tls/key.pem -pubout -passin pass:)
test "$public" = "$(openssl x509 -in tls/cert.pem -pubkey -noout)"
# The image runs as UID 100. The host release directory remains private.
chmod 644 bao.hcl tls/cert.pem
setfacl -b tls tls/key.pem
chmod 700 tls
chmod 600 tls/key.pem
setfacl -m u:100:rx tls
setfacl -m u:100:r tls/key.pem
docker compose -f compose.yml config --quiet
