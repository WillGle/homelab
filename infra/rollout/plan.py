"""Create a scoped offline plan using the authenticated Ryzen SSH connection."""

import os
import subprocess
import sys
from watch import BASE, PRIVATE, remote
from guard import GUESTS

(target,) = sys.argv[1:]
if target not in GUESTS:
    raise SystemExit("Unknown target")
os.umask(0o077)
private = PRIVATE / "rollout"
cert = private / "ryzen-ca.pem"
cert.write_text(remote("pve-hp-ryzen", "cat /etc/pve/pve-root-ca.pem"))
# A real API credential is required only for apply. Any remote refresh
# attempted with this deliberately invalid value must fail.
env = dict(
    os.environ,
    KEPLER_OFFLINE="1",
    SSL_CERT_FILE=str(cert),
    PROXMOX_VE_API_TOKEN="offline@pve!plan=00000000-0000-0000-0000-000000000000",
)
subprocess.run(
    ["bash", "infra/rollout/plan-platform.sh", target], cwd=BASE, env=env, check=True
)
