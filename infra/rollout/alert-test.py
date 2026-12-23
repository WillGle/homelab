"""Send one clearly labelled drill and recovery to the configured operator."""

from datetime import datetime, timedelta, timezone
import json
import re
import shlex
import time

from watch import BASE, remote

node = "pve-hp-ryzen"
owner = next(
    l.split("=", 1)[1].strip().strip("'\"")
    for l in (BASE / ".env").read_text().splitlines()
    if l.startswith("PLANK_ALERT_TO=")
)
receivers = remote(node, "grep -E '^ *-? *to:' /etc/prometheus/alertmanager.yml")
emails = [l.split("to:", 1)[1].strip().strip("'\"") for l in receivers.splitlines()]
if not re.fullmatch(r"[\w.+-]+@[\w.-]+", owner) or emails != [owner]:
    raise SystemExit("Recipient mismatch")
endpoint = "http://$(tailscale ip -4):9093"


def counts():
    text = remote(node, "curl -fsS --max-time 5 " + endpoint + "/metrics")
    return [
        sum(
            float(l.split()[-1])
            for l in text.splitlines()
            if l.startswith(key + '{integration="email"')
        )
        for key in [
            "alertmanager_notifications_total",
            "alertmanager_notifications_failed_total",
        ]
    ]


def send(name, summary, start, end):
    data = [
        {
            "labels": {
                "hostname": node,
                "alertname": name,
                "severity": "page",
                "job": "kepler-drill",
            },
            "annotations": {
                "summary": summary,
                "description": "Scheduled test only. Customer traffic is unaffected.",
            },
            "startsAt": start.isoformat(),
            "endsAt": end.isoformat(),
        }
    ]
    remote(
        node,
        "curl -fsS --max-time 5 -H 'Content-Type: application/json' --data "
        + shlex.quote(json.dumps(data))
        + " "
        + endpoint
        + "/api/v2/alerts",
    )


name = "KeplerBackupFailureTest"
summary = "Simulated backup failure"
before = counts()
start = datetime.now(timezone.utc)
send(name, summary, start, start + timedelta(minutes=3))
try:
    time.sleep(25)
    middle = counts()
finally:
    send(name, summary, start, datetime.now(timezone.utc))
time.sleep(40)
after = counts()
print("Email attempts before, during and after the drill", before, middle, after)
if not (before[0] < middle[0] < after[0] and before[1] == after[1]):
    raise SystemExit("Verify delivery in the operator inbox")
