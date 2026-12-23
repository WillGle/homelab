#!/usr/bin/env bash
set -euo pipefail
container=${1:?Provide the OpenBao container ID}
docker inspect "$container" | jq -e '
    length == 1 and (.[0] | .HostConfig.Privileged == false and .HostConfig.NetworkMode == "none" and
    ((.HostConfig.PortBindings // {}) | length == 0) and
    any(.Mounts[]; .Destination == "/kepler/bao.hcl" and .RW == false) and
    any(.Mounts[]; .Destination == "/kepler/tls" and .RW == false) and
    any(.Mounts[]; .Destination == "/openbao/file" and .Type == "volume" and .RW))
' >/dev/null
