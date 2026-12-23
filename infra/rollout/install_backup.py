"""Prepare the restricted receiver and enable the verified daily backup on Ryzen."""

import argparse
import base64
import fcntl
import json
import re
import shlex
import subprocess
import time
from pathlib import Path
from datetime import datetime

from guard import window, require, read_samples
from watch import BASE, PRIVATE, remote

MINI = "pve-mini"
RYZEN = "pve-hp-ryzen"
FILES = BASE / "infra/ansible/playbooks/files"
BACKUP = Path(__file__).parent / "backup"
LIB = "/usr/local/libexec/kepler-backup"
CFG = "/etc/kepler-backup"
HISTORY = "/var/backups/kepler-rollout-p0"


def execute(host, cmd):
    pre = f'set -euo pipefail; umask 077; test "$(hostname -s)" = {host}; '
    try:
        return remote(host, "bash -c " + shlex.quote(pre + cmd)).strip()
    except subprocess.CalledProcessError as exc:
        raise SystemExit(
            f"{host} step failed (exit {exc.returncode}): {exc.stdout[-220:]}"
        ) from None


def install(host, content, path, mode="600"):
    blob = base64.b64encode(content.encode()).decode()
    execute(
        host,
        f"""tmp=$(mktemp)
trap 'rm -f "$tmp"' EXIT
printf %s {blob} | base64 -d >"$tmp"
install -m {mode} "$tmp" {path}""",
    )


def key(host, command):
    result = execute(host, command)
    require(re.fullmatch("ssh-ed25519 [A-Za-z0-9+/=]+", result), "Invalid public key")
    return result


def prepare():
    source = execute(MINI, "tailscale ip -4")
    import ipaddress

    require(
        ipaddress.ip_address(source) in ipaddress.ip_network("100.64.0.0/10"),
        "Unexpected SSH address",
    )
    server_key = key(MINI, "cut -d' ' -f1,2 /etc/ssh/ssh_host_ed25519_key.pub")
    pub = key(
        RYZEN,
        f"""install -d -m 700 {CFG} {LIB} {HISTORY}
cd {CFG}
if ! test -e capture; then ssh-keygen -q -N '' -t ed25519 -f capture; fi
ssh-keygen -y -f capture | cut -d' ' -f1,2""",
    )
    install(RYZEN, "pve-mini " + server_key + "\n", CFG + "/known_hosts")
    install(RYZEN, source + "\n", CFG + "/source")
    for item in [
        FILES / "backup-openbranch.sh",
        FILES / "verify-openbranch.py",
        BACKUP / "run.sh",
    ]:
        install(RYZEN, item.read_text(), LIB + "/" + item.name, "700")
    for unit in ("kepler-backup.service", "kepler-backup.timer"):
        install(
            RYZEN, (BACKUP / unit).read_text(), "/etc/systemd/system/" + unit, "644"
        )
    execute(
        RYZEN,
        """mkdir -p /var/lib/plank
systemd-analyze verify /etc/systemd/system/kepler-backup.{service,timer}
systemctl daemon-reload""",
    )
    dispatcher = "/usr/local/libexec/plank-openbranch-source"
    execute(MINI, f"mkdir -p /usr/local/libexec; test ! -L {dispatcher}")
    install(MINI, (FILES / "openbranch-source.sh").read_text(), dispatcher, "700")
    line = f'restrict,command="/bin/bash {dispatcher}" {pub} kepler-openbranch-capture'
    execute(
        MINI,
        f"""bash -n {dispatcher}
cd /root/.ssh
test ! -L authorized_keys2
if ! test -e authorized_keys2; then touch authorized_keys2; fi
test "$(stat -c '%a:%u:%F' authorized_keys2)" = '600:0:regular file' || test "$(stat -c '%a:%u:%F' authorized_keys2)" = '600:0:regular empty file'
exec 9>>authorized_keys2
flock -n 9
! grep -Fq '{pub}' authorized_keys || exit 1
if grep -Fq '{pub}' authorized_keys2; then
    grep -Fxq '{line}' authorized_keys2
else
    printf '%s\\n' '{line}' >&9
fi""",
    )
    execute(
        RYZEN,
        f"""cd {CFG}
opts=(-F /dev/null -i capture -o IdentitiesOnly=yes -o BatchMode=yes -o StrictHostKeyChecking=yes -o HostKeyAlias=pve-mini -o UserKnownHostsFile={CFG}/known_hosts -o GlobalKnownHostsFile=/dev/null -o ConnectTimeout=5 root@{source})
ssh "${{opts[@]}}" "plank-openbranch-v1 images" | grep -q openbranch-prod-worker-1
rc=0
ssh "${{opts[@]}}" "true" || rc=$?
test "$rc" = 2""",
    )
    print("Source key confirmed. Image reads allowed and unrestricted commands denied.")


def monitoring():
    tpl = FILES / "monitoring/templates/plank-email.tmpl"
    rules = FILES / "monitoring/rules/backup.yml"
    install(RYZEN, tpl.read_text(), HISTORY + "/email.new")
    install(RYZEN, rules.read_text(), HISTORY + "/backup.new.yml")
    print(
        execute(
            RYZEN,
            f'''cd /etc/prometheus
d={HISTORY}
for f in alertmanager.yml plank-email.tmpl rules/backup.yml; do
  if ! test -e "$d/${{f##*/}}"; then cp -p "$f" "$d/"; fi
done
promtool check rules "$d/backup.new.yml"
python3 - <<'PYTHON'
from pathlib import Path
from datetime import datetime
p=Path('alertmanager.yml')
s=p.read_text()
if 'job="kepler-drill"' not in s:
    assert s.count('  routes:\\n') == 1
    s=s.replace('  routes:\\n',"""  routes:
    - matchers:
        - job="kepler-drill"
      receiver: email-main
      group_wait: 10s
      group_interval: 20s
""")
if 'send_resolved:' not in s:
    assert s.count('      - headers:')==1
    s=s.replace('      - headers:', '      - send_resolved: true\\n        headers:')
assert 'send_resolved: true' in s
p.write_text(s)
PYTHON
restore() {{
  cp -p "$d/alertmanager.yml" "$d/plank-email.tmpl" .
  cp -p "$d/backup.yml" rules/
  systemctl kill --kill-whom=main -s HUP prometheus-alertmanager prometheus
}}
trap restore ERR
cat "$d/email.new" >plank-email.tmpl
cat "$d/backup.new.yml" >rules/backup.yml
amtool check-config alertmanager.yml >/dev/null
promtool check config prometheus.yml >/dev/null
systemctl kill --kill-whom=main -s HUP prometheus-alertmanager prometheus
sleep 3
for port in 9093 9090; do
 curl -fsS "http://$(tailscale ip -4):$port/metrics" | grep -E '^(prometheus|alertmanager)_config_last_reload_successful 1$'
done''',
        )
    )


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("step", choices=["prepare", "monitoring", "enable"])
    args = parser.parse_args()
    with (PRIVATE / "rollout/p0.lock").open("w") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        print(
            window(
                read_samples(PRIVATE / "rollout-p0.jsonl"),
                900,
                time.time(),
            )
        )
        point = max((BASE / "backups").glob("openbranch-prod-*"))
        subprocess.run(
            [
                "python3",
                str(FILES / "verify-openbranch.py"),
                str(point),
                "--check-ingress",
                "--check-age",
            ],
            check=True,
        )
        timestamp = next(
            l.split(": ", 1)[1]
            for l in (point / "manifest.txt").read_text().splitlines()
            if l.startswith("database-dump-start-utc: ")
        )
        require(
            time.time() - datetime.fromisoformat(timestamp).timestamp() < 1800,
            "Take a fresh point before the change",
        )
        if args.step == "prepare":
            prepare()
        elif args.step == "monitoring":
            monitoring()
        else:
            print(
                execute(
                    RYZEN,
                    "systemctl enable --now kepler-backup.timer; systemctl list-timers kepler-backup.timer",
                )
            )
