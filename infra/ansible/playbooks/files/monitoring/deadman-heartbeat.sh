#!/usr/bin/env bash
# POST a heartbeat to the Cloudflare Worker dead-man endpoint.
# Config (/etc/plank/deadman.env, root-only): DEADMAN_URL, DEADMAN_NODE, DEADMAN_TOKEN
set -u
ENV_FILE=${DEADMAN_ENV_FILE:-/etc/plank/deadman.env}
set -a
# shellcheck disable=SC1090
. "$ENV_FILE"
set +a
: "${DEADMAN_URL:?DEADMAN_URL unset}"
: "${DEADMAN_NODE:?DEADMAN_NODE unset}"
: "${DEADMAN_TOKEN:?DEADMAN_TOKEN unset}"
curl -fsS --max-time 10 --retry 2 \
  -H "Authorization: Bearer ${DEADMAN_TOKEN}" \
  -X POST "${DEADMAN_URL%/}/hb/${DEADMAN_NODE}" >/dev/null
