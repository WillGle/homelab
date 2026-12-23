# Kepler change checks

Run commands from the repository root. Follow the [rollout plan](../../docs/src/kepler-rollout.md).
Run `just inventory-check` and `just inventory-drift` for both sites.
Identify each guest by node and VMID. Keep Mini CT 100 and 108 online
and outside provisioning. Lock the service and record the revision,
route, image digest, backup and rollback steps before each change.

## Observe OpenBranch

Use one collector. Check existing user services before starting one.
Keep stderr separate from the private sample log.

The current collector and restore timer run under the operator's systemd
user manager. Check them before leaving the machine unattended.

```sh
loginctl show-user "$USER" -p Linger -p State
systemctl --user show kepler-p0-successor.service kepler-p0-confirm.service kepler-p0-phase-check.service kepler-p0-restore.timer -p Id -p ActiveState -p NextElapseUSecRealtime
```

With lingering disabled, closing the last session can stop the user
manager. Keep one session open and the machine awake. After a reboot,
check for missing transient units and verify sample continuity. The Ryzen
backup timer runs independently. If the local restore missed its run,
verify the new point with the recorded previous directory name below.

For a new foreground collector, run the following command only if the
existing collector has stopped.

```sh
umask 077
SAMPLES=3000 python3 infra/rollout/watch.py >>plank-private/rollout-p0.jsonl
```

Use `--after-pid PID` only to follow a running collector on the same log.
Run these checks in a separate shell. Set SINCE to the change completion
time in Unix seconds. Check the baseline before changing anything.

```sh
python3 infra/rollout/guard.py plank-private/rollout-p0.jsonl --minutes 15
python3 infra/rollout/guard.py plank-private/rollout-p0.jsonl --minutes 30 --since "$SINCE"
python3 infra/rollout/guard.py plank-private/rollout-p0.jsonl --minutes 1440 --since "$SINCE"
```

For a timing estimate, run
`python3 infra/rollout/guard.py plank-private/rollout-p0.jsonl --progress --since "$SINCE"`.
The estimate uses Unix seconds and cannot approve a change. Review any
interruption before using the new start time for the 24-hour check.

Every sample must pass. Gaps over 40 seconds break the window. Preserve
all samples and restart the window after a failure. Run
`python3 infra/rollout/confirm_probe.py >>plank-private/rollout/confirmations.jsonl`
to compare Ryzen IPv4 and Canada IPv6 during failures.

## Backup and recovery

Verify pinned SSH keys and the vault mount. Run
`python3 infra/rollout/preflight.py` before production changes.
For first installation, hold the P0 lock, pass the baseline and use a
recovery point less than 30 minutes old. Check each step before continuing.

```sh
python3 infra/rollout/install_backup.py prepare
python3 infra/rollout/install_backup.py monitoring
python3 infra/rollout/install_backup.py enable
```

Prepare creates a dedicated Ryzen key and restricts its command on Mini.
Verify the systemd bind mount points to the expected disk. Check the
02:15 ICT timer with `python3 infra/rollout/backup_status.py`. The command omits
journal entries and metric labels. Review storage at 21 points. The limit is 30.
Use preview.py and alert-test.py only for approved drills.

Record the previous backup directory name in PREVIOUS. Use a private
image directory. Check the images and layers while Mini is online.

```sh
python3 infra/rollout/check_images.py /private/image-directory
python3 infra/rollout/verify_scheduled.py /private/image-directory --after "$PREVIOUS"
python3 infra/rollout/restore_preflight.py
```

The scheduled check requires a newer point, checks the 4 GiB limit,
checksums and ingress, and tests an isolated Docker restore before
switching `backups/current`. Keep the previous point. The Ryzen preflight
leaves CT 107 stopped.

## Rollback

On Ryzen run `systemctl disable --now kepler-backup.timer`. Let any active
capture finish. Remove only the kepler-openbranch-capture entry from
Mini's /root/.ssh/authorized_keys2. Restore alertmanager.yml,
plank-email.tmpl and rules/backup.yml from /var/backups/kepler-rollout-p0
under /etc/prometheus. Validate with amtool and promtool before reloading.
Resume manual backups and verify a restore.

## Platform checks

Run `python3 infra/rollout/plan.py bao` for an offline plan with dummy
values in plank-private/rollout/offline/. Never apply that plan.
For `bash infra/rollout/plan-platform.sh bao`, verify the Ryzen CA,
template and SSH key. Use a scoped expiring PROXMOX_VE_API_TOKEN.
Allow one expected create and zero updates or deletions. Keep OpenBao
sealed and uninitialized until key holders are ready.

```sh
promtool test rules tests/integration/rollout/alert-rules.yml
bash tests/integration/rollout/openbao-smoke.sh
python3 infra/rollout/cloudflare_check.py
python3 infra/rollout/registry_coverage.py
```

The smoke test needs Docker Compose, jq, OpenSSL and setfacl. Use a
read-only Cloudflare token from the environment or a mode 0600 .env.
Keep Draw storage disabled if the Access application cannot be verified absent.
Registry coverage checks tagged manifests only.

Use only kepler-stage in the private kepler_candidates inventory.
Set kepler_node to pve-hp-ryzen, kepler_vmid to integer 110 and
release_root to /opt/kepler/staging. Verify the platform-stage SSH key
and loopback ports 18950–18952. See the [platform guide](../../platform/README.md).
