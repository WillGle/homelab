# Kepler platform services

These Compose files are release candidates. See the [rollout record](../infra/rollout/kepler-rollout.md)
before changing a live service. Keep production secrets out of Git.

| Service | Boundary | Deployment check |
|---|---|---|
| OpenBao | Private Raft data and TLS inside an isolated container | Check `bao status -format=json` inside the container. Leave it sealed and uninitialized. |
| Kanidm | Dedicated identity data and a private listener | Verify the certificate for the intended issuer and the exact OIDC callbacks before enabling sign-in. |
| Glance | Loopback only | Use a private SSH forward. Check service links and restrict access to the dashboard. |
| Loki and Alloy | Only approved health events reach local Loki | Run the logging smoke test. Keep seven days of events and check disk growth. |
| Restic | Separate mount, password and verified export | Check the mount source before every run. Restore into an empty directory. |

## Test on the operator machine

Use Docker Compose, Ansible, jq, OpenSSL, setfacl and Restic. The tests use disposable
data and temporary container names. Keep ports 18950, 18951, 18952, 18955, 18956, 18957 and 18958
free on loopback.

```sh
bash tests/integration/rollout/target-smoke.sh
bash tests/integration/rollout/release-smoke.sh
bash tests/integration/rollout/glance-smoke.sh
bash tests/integration/rollout/logging-smoke.sh
bash tests/integration/rollout/rotation-smoke.sh
bash tests/integration/rollout/openbao-smoke.sh
bash tests/integration/rollout/identity-smoke.sh
bash tests/integration/rollout/restic-smoke.sh
```

## Backup storage

Set BACKUP_MOUNT and BACKUP_DEVICE to the reviewed mount and its exact
findmnt source. Set VERIFIED_EXPORT to an absolute directory containing
only a verified export. Use an absolute RESTIC_PASSWORD_FILE outside that
directory on a separate device from the repository. The password file
must be owned by the operator with mode 0600. Keep an independent recovery
copy. Run `bash platform/backup/restic.sh init` once on a new repository.
The backup command checks every pack and prints a full snapshot ID.
Save that ID with the export checksums in a protected recovery record.
Restore by ID to an empty directory owned by the operator with mode 0700.
Keep VERIFIED_EXPORT set to the original absolute path even if the
source is offline. No command prunes an old snapshot.

```sh
snapshot=$(bash platform/backup/restic.sh backup) || exit 1
mkdir -m 700 /private/recovery
bash platform/backup/restic.sh restore /private/recovery "$snapshot"
```

Check the recovered files against the original export checksums before
starting an isolated application restore.

## Identity recovery

The disposable identity test uses a one-day certificate for auth.kepler.test.
It stops the test instance, runs `kanidmd database backup -C gzip` to a file
ending in `.json.gz`, restores that file offline and verifies HTTPS again.
The extension must match the compression. Keep live identity backups and
TLS keys in separate protected storage. Never run the disposable cleanup
against an existing project.

## Dashboard

Set KEPLER_METRICS_URL to a private Prometheus base URL reachable from
the Glance container. Use the private network and restrict access to the
dashboard host. Keep credentials out of the URL. The default points to
container loopback and cannot reach a remote server.

Glance requests a single age in seconds and refreshes its cache every
minute. A negative or invalid age means the timestamp is unavailable.
A backup older than 24 hours is overdue. A recent timestamp alone does
not prove the latest job succeeded. Check the timer and restore record.

## First OpenBao installation

Use only a fresh CT 120 on Ryzen after the rollout checks pass. Verify its
SSH host key through the Proxmox console. Use a private inventory with
only `kepler-bao` in groups `docker_hosts` and `kepler_bao`. Set
`kepler_node` to `pve-hp-ryzen` and `kepler_vmid` to the integer 120.
Check the target list before installing Docker. Run from infra/ansible.

```sh
ansible-playbook -i /private/bao.yml playbooks/02-docker.yml --limit kepler-bao --list-hosts
ansible-playbook -i /private/bao.yml playbooks/02-docker.yml --limit kepler-bao
ansible-playbook -i /private/bao.yml playbooks/prepare-openbao.yml --limit kepler-bao
```

The Docker playbook accepts a single Debian 12 amd64 target. It checks
the guest hostname before changing packages. It pins the Docker APT key
by SHA-256. If the download changes, verify the new primary fingerprint
against Docker's published key before updating the checksum.

The OpenBao installation requires an empty Docker engine. It generates a 90-day
loopback certificate in the guest. Review renewal before day 83.
Keep the guest isolated and uninitialized. Check status on CT 120 with
`docker compose -p kepler-bao exec -T bao bao status -format=json` from
/opt/kepler/openbao. Exit code 2 means sealed. Confirm initialized is false.
To stop the service, run `docker compose -p kepler-bao stop` there.
Keep the volume and TLS files. Review any failed installation before retrying.

## Log limits

Alloy accepts only the listed service health events. It allows five events
per second with a burst of 30 and drops excess events. Keep Prometheus
as the primary alert source. This stream can omit events during a burst.

Docker retains up to three local log files of about 10 MiB per container.
The rotation test writes synthetic output and checks that the oldest marker
disappears while the final marker remains. This limit covers container
output only. Loki stores indexed events separately for seven days.
Verify disk usage on the guest before enabling live collection. Reserve
space for the operating system, indexes and compaction.
