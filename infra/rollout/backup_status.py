"""Read aggregate timer and alert state. No sensitive labels or log bodies."""

from watch import remote

print(
    remote(
        "pve-hp-ryzen",
        """set -eu
systemctl show kepler-backup.service -p Result -p ActiveState -p ExecMainStatus
systemctl show kepler-backup.timer -p ActiveState -p UnitFileState -p NextElapseUSecRealtime
awk '$1 ~ /^plank_backup_point_timestamp_seconds/ && $NF ~ /^[0-9]+$/ {print "backup_timestamp", $NF}
     $1 == "kepler_openbranch_backup_success" && $2 ~ /^[01]$/ {print "backup_success", $2}' /var/lib/prometheus/node-exporter/*.prom
curl -fs --max-time 10 http://$(tailscale ip -4):9090/api/v1/alerts | python3 -c 'import json,sys;print([(a["labels"]["alertname"],a["state"]) for a in json.load(sys.stdin)["data"]["alerts"] if "Backup" in a["labels"]["alertname"] or "Capture" in a["labels"]["alertname"]])'
""",
    )
)
