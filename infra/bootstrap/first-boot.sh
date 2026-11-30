# Appended after the approved host identity and network by provision.py.
set -eu
umask 077

state=/var/lib/plank-bootstrap
install -d -m 0700 "$state"
rm -f "$state/ready"
[ "$(hostname -s)" = "$node" ]
[ "$(tr '[:upper:]' '[:lower:]' </sys/class/dmi/id/product_uuid)" = "$uuid" ]
command -v python3 >/dev/null
/usr/sbin/sshd -t
[ -s /etc/machine-id ]
[ -s /etc/ssh/ssh_host_ed25519_key.pub ]
[ -s /root/.ssh/authorized_keys ]

# ip can spell an IPv6 address differently from the source profile.
python3 - "$cidr" "$gateway" "$dns" <<'PYTHON'
import ipaddress
import json
import subprocess
import sys

interface = ipaddress.ip_interface(sys.argv[1])
gateway = ipaddress.ip_address(sys.argv[2])
dns = ipaddress.ip_address(sys.argv[3])
info = json.loads(subprocess.check_output(["ip", "-json", "address", "show", "dev", "vmbr0"]))
if not any(ipaddress.ip_interface(f"{entry['local']}/{entry['prefixlen']}") == interface
           and not (entry.get("tentative") or entry.get("dadfailed"))
           for entry in info[0]["addr_info"]):
    raise SystemExit("Installer management address is missing or not usable.")
routes = json.loads(subprocess.check_output(["ip", f"-{gateway.version}", "-json", "route", "show", "default"]))
if not any(route.get("dev") == "vmbr0" and "gateway" in route
           and ipaddress.ip_address(route["gateway"]) == gateway for route in routes):
    raise SystemExit("Installer default route is missing.")
with open("/etc/resolv.conf") as resolver:
    if not any(len(fields) >= 2 and fields[0] == "nameserver" and ipaddress.ip_address(fields[1]) == dns
               for line in resolver if (fields := line.split())):
        raise SystemExit("Installer resolver is missing.")
PYTHON
timeout 6 ping -I vmbr0 -c 1 -W 3 "$gateway" >/dev/null
fingerprint=$(ssh-keygen -lf /etc/ssh/ssh_host_ed25519_key.pub)
printf '%s\n' "$fingerprint" | awk '{print $2}' >"$state/host-key"
printf 'plank-bootstrap-v1\n' >"$state/pending"
mv "$state/pending" "$state/ready"
printf 'Bootstrap ready. Verify the console fingerprint before connecting: '
cat "$state/host-key"
