#!/usr/bin/env bash
# Install the pinned smartctl_exporter binary and a systemd unit with
# auto-discovered devices. Idempotent: if the pinned binary and an existing
# unit are already present, the host is left unchanged.
set -euo pipefail

VERSION=0.14.0
TARBALL_SHA256=875983cd27affc5a682401930e5a8eea3f06c325fe6d6a7228c5547d882685b3
BINARY_SHA256=8e94747233a0d4e6b035bb2681a9663a631714b8e78eb9d8f229ca945dddd219
LISTEN=${SMARTCTL_LISTEN:-:9633}
BIN=/usr/local/bin/smartctl_exporter
UNIT=/etc/systemd/system/prometheus-smartctl-exporter.service
URL="https://github.com/prometheus-community/smartctl_exporter/releases/download/v${VERSION}/smartctl_exporter-${VERSION}.linux-amd64.tar.gz"

sha_of() { sha256sum "$1" | cut -d' ' -f1; }

if [ -x "$BIN" ] && [ "$(sha_of "$BIN")" = "$BINARY_SHA256" ]; then
  echo "smartctl_exporter ${VERSION} binary already present; checking unit"
fi

command -v smartctl >/dev/null || apt-get install -y smartmontools

# Preferred: binary staged by Ansible from the controller (hosts may have
# no direct GitHub route, e.g. IPv6-only). Fallback: download on this host.
install_binary() {
  if [ -n "${SMARTCTL_BINARY_SRC:-}" ] && [ -f "$SMARTCTL_BINARY_SRC" ]; then
    [ "$(sha_of "$SMARTCTL_BINARY_SRC")" = "$BINARY_SHA256" ] || { echo "staged binary checksum mismatch" >&2; exit 1; }
    install -m 0755 "$SMARTCTL_BINARY_SRC" "$BIN"
    return
  fi
  local tmp
  tmp=$(mktemp -d)
  trap 'rm -rf "$tmp"' RETURN
  curl -fsSL -o "$tmp/s.tgz" "$URL"
  [ "$(sha_of "$tmp/s.tgz")" = "$TARBALL_SHA256" ] || { echo "tarball checksum mismatch" >&2; exit 1; }
  tar -xzf "$tmp/s.tgz" -C "$tmp"
  install -m 0755 "$tmp/smartctl_exporter-${VERSION}.linux-amd64/smartctl_exporter" "$BIN"
}
install_binary
[ "$(sha_of "$BIN")" = "$BINARY_SHA256" ] || { echo "binary checksum mismatch" >&2; exit 1; }

# Discover whole disks by stable by-id links, deduplicated by canonical
# device. Preference: wwn-* and nvme-eui.* (stable across enclosures),
# then nvme-*, then ata-* as fallback for devices not seen yet.
declare -A SEEN=()
flags=()
add_device() {
  local dev=$1 typ=$2 canon
  case "$dev" in *-part*) return 0;; esac
  [ -e "$dev" ] || return 0
  canon=$(readlink -f "$dev")
  [ -n "${SEEN[$canon]:-}" ] && return 0
  SEEN[$canon]=1
  flags+=("--smartctl.device=${dev};${typ}")
}
for d in /dev/disk/by-id/wwn-*; do add_device "$d" sat; done
for d in /dev/disk/by-id/nvme-eui.*; do add_device "$d" nvme; done
for d in /dev/disk/by-id/nvme-*; do add_device "$d" nvme; done
for d in /dev/disk/by-id/ata-*; do add_device "$d" sat; done

joined=""
for f in "${flags[@]}"; do
  joined+=" \\
  '${f}'"
done
TMPUNIT=$(mktemp)
cat > "$TMPUNIT" <<EOF
[Unit]
Description=Prometheus SMART exporter
After=network-online.target
Wants=network-online.target

[Service]
Type=simple
User=root
ExecStart=${BIN} \\
  --smartctl.path=/usr/sbin/smartctl \\
  --smartctl.interval=60s${joined} \\
  ${SMARTCTL_LISTEN_FLAGS:-"--web.listen-address=${LISTEN}"}
Restart=on-failure
RestartSec=5

[Install]
WantedBy=multi-user.target
EOF

if [ -f "$UNIT" ] && cmp -s "$TMPUNIT" "$UNIT"; then
  echo "smartctl_exporter unit unchanged; leaving service as is"
  rm -f "$TMPUNIT"
  exit 0
fi
install -m 0644 "$TMPUNIT" "$UNIT"
rm -f "$TMPUNIT"
systemctl daemon-reload
systemctl enable prometheus-smartctl-exporter.service
systemctl restart prometheus-smartctl-exporter.service
echo "smartctl_exporter ${VERSION} installed, listen=${LISTEN}, devices=${#flags[@]}"
