# Incident response and recovery

For an outage, go to the [incident procedure](#incident-procedure).
For a drill, use the capture and isolated restore commands below. The
site recovery procedure is **PROPOSED**. Execute mutating recovery steps only
during an authorized incident or rehearsal. See [failure matrix](../concepts/reliability.md#failure-scenario-matrix)
and [backup contract](../concepts/backup-and-dr.md).

## OpenBranch backup and isolated restore

Ryzen runs `kepler-backup.timer` daily at 02:15 Vietnam time.
Run `python3 infra/rollout/backup_status.py` from the operator checkout.
Check the last successful dump timestamp and the next timer run.
Use the [operator checklist](https://github.com/WillGle/homelab/blob/main/infra/rollout/README.md) to verify a
scheduled point, restore it in isolation or revert to manual captures.

### Capture a backup manually

For a manual capture on an operator-controlled receiver, create a private mode 0700 directory on
an approved filesystem. Check the mount source with `findmnt -T`. Pass the
known mount and source explicitly. The receiver uses its default SSH key or
agent and verifies the host key under the `pve-mini` alias. Keep artifacts
out of Git.

```sh
just backup vn /private/connections.ini /mounted/private/openbranch /mounted /dev/expected-device
just verify-backup /mounted/private/openbranch/openbranch-prod-POINT
just backup-status /mounted/private/openbranch/openbranch-prod-POINT
```

The capture requires the expected filesystem, an 11 GiB free-space reserve
plus its aggregate capture budget, and fewer than 30 points. Set
`OPENBRANCH_CAPTURE_MAX_MIB` and `OPENBRANCH_CAPTURE_STREAM_SECONDS` on the
receiver for the measured dataset and link. Defaults are 1024 MiB for one
complete capture and 900 seconds per stream. Capture rejects changed file
references, changed running images or mismatched originals. Failed captures
remove their partial files. Review retention at the 30-point limit and
keep a known-good point before pruning. The private receiver stores
production credentials and user data.

### Set up a scheduled receiver

For a scheduled receiver, use a newly generated dedicated Ed25519 key.
After approval, run `install-openbranch-capture-key.yml` on Mini, passing
`openbranch_capture_public_key` as the absolute path to its public key.
The play installs a root-owned read dispatcher and an OpenSSH
`restrict,command=...` entry in the host-local secondary key file.
Set `OPENBRANCH_CAPTURE_IDENTITY` to
the receiver's private key path (0600). Verify the expected read streams
and rejection of arbitrary commands with that key. Require a delivered
failure notification before scheduling.

### Test a restore in isolation

For an isolated operator rehearsal, verify the private image archive
checksums. Run the restore with the archive directory. It resolves the
exact Docker image identities and loads any missing image:

```sh
cd /private/image-archive
sha256sum -c images.SHA256SUMS
cd /path/to/homelab
bash tests/reliability/restore-openbranch.sh /mounted/private/openbranch/openbranch-prod-POINT /private/image-archive
```

The rehearsal uses a disposable PostgreSQL 16 instance and the captured web
image ID. It restores roles and data, compares recovered file references to
the verified originals, exercises a rolled-back database write, and checks
the DB-backed public Blog page over loopback. Separately, it restores the
exact worker image and checks extraction queue startup. The three containers
share an isolated namespace with no external interface or published port.
Before importing records, the script checks the database network, port
bindings and temporary data mount. It also checks the web and worker
network settings. The role dump is sensitive. The restored web and worker
roles use temporary passwords. The test leaves gateway and mail settings
unused and removes disposable containers and scratch data.
For an actual recovery, recover the environment, ingress token and origin
credentials from the sealed config archives. Reset role passwords by the
approved credential procedure before permitting application traffic.

### November 2026 test results

**VERIFIED · 2026-11-29 lab run.** The 14:07:58 UTC point was 17m36s old
when verification began. It took 7 seconds including the preflight and 4
seconds after resolving images. The restored database matched all 10
file references and the DB-backed read succeeded. Host provisioning,
transfer, gateway recovery, credential retrieval and public traffic
switching are additional steps in site recovery.

**VERIFIED · worker rehearsal.** On the operator's local Docker engine,
the same point restored the database and web checks again in five seconds
after image resolution. The exact worker image reached extraction queue
readiness in a further two seconds.

**VERIFIED · 2026-11-29 16:12:49 UTC production point.** The earlier ingress
archive lacked the dedicated relay account's authorized key. Capture now
includes the private relay authorization and SSH daemon configuration.
Point creation and sealing verify that the archived public key matches the
gateway's authorization for the loopback listener. The fresh point passed
all nine artifact checks, ten originals checks and three OCI identity
checks. Its isolated PostgreSQL and web restore took six seconds after
image resolution. Worker readiness took one more second. The archived
Caddy OpenBranch route passed a separate loopback test with a disposable
backend, including forwarded reads and HTTP-to-HTTPS redirect. A full
gateway rebuild, SSH reconnection, Tunnel recovery and Lenovo restore
remain pending.

**VERIFIED · 2026-11-30 local cold-cache rehearsal.** The 2026-11-29
16:12:49 UTC point passed nine artifact checks and matched all ten active
original references. An initially empty rootless Podman store, accessed
through its local Docker-compatible API, loaded the three checksum-verified
archives and verified their captured image identities in 56 seconds.
The isolated PostgreSQL write and DB-backed web read passed in 14 seconds.
The worker reached queue readiness in a further four seconds. This run
used the operator's local protected artifacts. Key retrieval and a Canada
transfer, decryption and restore still need acceptance.

### Encrypted Canada copy

Use an operator-approved `age` recipient file. Store the corresponding
private identity separately from Lenovo, the production site, and the
normal backup receiver. Ensure an authorized recovery operator can
retrieve an offline copy and confirm that it derives the expected public
recipient. Keep the printed ciphertext SHA-256 in that private recovery
record. Encrypt on the operator receiver before transferring sensitive
runtime or ingress archives.

```sh
bash infra/ansible/playbooks/files/seal-openbranch.sh \
  /private/openbranch-prod-POINT /private/image-archive /private/age-recipients /private/sealed
```

The destination must be mode 0700. The command checks the point's age,
capture manifest and gateway relay configuration. It also verifies all
three OCI archives against the captured running image identities. It publishes one
immutable `.tar.age` file and reports the ciphertext digest. For an
approved copy, use `copy-openbranch-ca.yml` from `infra/ansible`, the
canonical inventory and the private connection overlay. Pass
`openbranch_sealed_point` as the absolute path and
`openbranch_sealed_sha256` as its recorded digest. Target only
`pve-lenovo-m920q`. Its receiver is `/var/lib/plank-recovery` on
`/dev/mapper/pve-root`. Transfer expects up to 512 MiB, a 16 GiB free-space
reserve plus staging space, and throttles SFTP to 2,048 kbit/s. Budget
about 25 minutes for this point at that cap, plus overhead. Publication
uses an atomic hard link after verifying the staged digest. Any existing
point must match the expected digest. Retention and deletions are
operator-owned.

#### Restore the encrypted copy

For an approved isolated recovery guest, copy the ciphertext out of the
Lenovo host-only directory. Compare its SHA-256 to the independently
stored one before decryption. In an owner-only scratch directory in that
guest, use `age --decrypt --identity /private/recovery-identity` to decrypt
and unpack with `tar --no-same-owner --no-same-permissions`. Verify both
`SHA256SUMS` and `images.SHA256SUMS`, then pass the extracted directory as
both arguments to the isolated restore command above. Remove the
decrypted scratch and offline identity from the disposable guest after
recording checks and durations. Recover live ingress and rotate
production credentials only during a separately approved promotion.

**VERIFIED · local encrypted restore rehearsal.** The production point and
three image archives yielded a 385,384,504-byte ciphertext in six seconds.
With a disposable identity and the local image cache, decryption through
verified web and worker readiness took 15 seconds. The restored point
matched all nine capture artifacts, ten original file references, and
three captured image identities. An attempted duplicate preserved the
original ciphertext. Operational key custody, transfer, and Lenovo
restore remain gated.

## Incident procedure

### 1. Identify the outage

Record the first bad external sample in UTC. Check public HTTPS from an independent network, then UI/API reachability, the reverse forward, app readiness, PostgreSQL and storage. Establish the affected layer and identify which origin can write.

### 2. Isolate the old writer

Choose in-place repair when data is intact and the outage permits it. Before restoring or changing ingress, fence the previous writer using independently verified isolation. If control or fencing cannot be confirmed, keep the candidate isolated and escalate.

### 3. Choose a recovery point

Select a checksum-verified consistent point. Calculate its age at the failure timestamp. Confirm destination capacity, host credentials, archived configuration and access to secrets. Use Ryzen for the local path if capacity is confirmed. Use Canada only with an approved usable copy and independent edge access.

### 4. Test the restored guest

Restore into an isolated guest. Verify PostgreSQL restoration, sample originals, application read/write acceptance against isolated data, worker state, application configuration and connector/reverse-forward readiness. Prevent job or email side effects during rehearsal.

### 5. Switch traffic to Canada if approved

After verification, fencing and approval, switch the reviewed proxied
DNS record to the separate Canada tunnel. Keep the previous record.
Test DNS, TLS and expected application behavior from outside the
affected site. Confirm a single write-capable origin, observe errors
and record elapsed service recovery and recovered point.
[Edge policy](../decisions/ADR-008-edge-free-only.md)

### 6. Roll back or return to Vietnam

For rollback before new writes, retain isolation and restore the previous route only to a healthy, verified sole writer. Once the recovery site has accepted writes, freeze or fence it, capture a final consistent transfer, restore and validate Vietnam, then return ingress and check single-writer operation again.

## Production failure and recovery flow

**PROPOSED · incident decision and site boundaries.** The local isolated
validation path is implemented. Live gateway recovery and Canada promotion
still require rehearsals. Branch labels describe trigger conditions.

```mermaid
flowchart TB
    E["External detection"] --> T["Triage and identify writer"]
    T --> F["Fence prior writer if activating a replacement"]
    F -->|"Local failure, viable survivor"| R
    F -->|"Vietnam lost, approved off-site copy"| C
    subgraph VN["Vietnam site"]
        M["Mini · in-place repair or failback target"]
        R["Ryzen · proposed guest restore<br/>Operator isolated restore implemented"]
    end
    subgraph CA["Canada site"]
        C["Lenovo · isolated geographic restore<br/>BLOCKED_APPROVAL"]
    end
    T -->|"In-place safe"| M
    R --> V["Validate data, app and ingress"]
    C --> V
    M --> V
    V -->|"Verified sole writer"| U["Expose route and verify externally"]
    V -->|"Failed gate"| H["Keep isolated and escalate"]
    U -->|"After geographic recovery"| B["Freeze and transfer new writes"]
    B --> M
```

## Independent bootstrap kit

**IMPLEMENTED · component and checksum validation. PROPOSED · complete
site reconstruction.** Keep a kit copy outside Vietnam and outside the
normal operator workstation. Use owner-only storage and verify a manifest
digest acquired independently. Build the source archive from the reviewed
Git commit with lockfiles, answer requirements, scripts and runbooks.
Prepare runnable tooling for the recovery workstation architecture.

```mermaid
flowchart LR
    Operator["Independent workstation and console"] --> Kit["Offline source, media, profiles and tooling"]
    Custody["Separate key and credential custody"] --> Decrypt["Verify and decrypt recovery artifacts"]
    Kit --> New["Provision and reconcile local management"]
    Kit --> Decrypt
    New --> Recover["Restore isolated application and gateway"]
    Decrypt --> Recover
    Recover --> Accept["Validate data, image IDs, worker and ingress"]
    Accept --> Activate["Separate approval for activation"]
    External["Registrar, Cloudflare, Tailscale and package services"] -.-> Activate
```

### Assemble the kit

In a mode-0700 kit directory, create a mode-0600 `manifest.json` keyed
by the component names below. Use `{"file":"filename","sha256":"digest"}`
entries where `digest` is the independently checked lowercase SHA-256.
All artifact files use mode 0600. Use a binary age envelope for protected
components and hold the private age identities elsewhere. A state scope
with no previous deployment can use `{"status":"not-created"}` for
`terraform_ca_state` or `terraform_edge_state` after checking its history.

| Component | Content |
|---|---|
| `source` | Offline Git bundle or clean source snapshot at the approved commit, including inventory, templates and lockfiles |
| `proxmox_iso`, `assistant` | Pinned stock ISO, and assistant package plus offline runtime dependencies and xorriso |
| `hardware_profiles` | Encrypted approved hardware, private connection profiles and site reservations |
| `ansible_collections`, `terraform_providers_and_locks` | Offline pinned collections, provider filesystem mirror, exact locks and versioned CLI prerequisites |
| `terraform_vn_state`, `terraform_ca_state`, `terraform_edge_state` | Separately encrypted state and inputs, with state lineage, serial, revision and checksum |
| `recovery_procedures` | Offline recovery order, acceptance criteria, repository URL and snapshot revision |
| `openbranch_recovery` | Encrypted PostgreSQL, originals, image archives and manifests from one usable checked point |
| `gateway_and_edge_recovery` | Encrypted site gateway configuration and authenticated, reviewed edge export when available |
| `independent_credential_instructions` | Offline retrieval instructions and independent verification contacts, without credential material |

### Validate the kit

Run `just validate-kit /private/kit`. This checks coverage, protected file
modes, the ISO pin, recorded hashes and age headers. Independently validate
decryption, contents, source revision, and freshness during rehearsal.
Keep the package and provider caches complete so provisioning can start
with no package repository, registry, GitHub or Mini connection.

| Dependency failure | Recovery entry point |
|---|---|
| Mini or Vietnam lost | Retrieve the off-site kit and key from separate custody. Establish local console and management, then restore from the independent ciphertext and verify fencing. |
| GitHub or runner lost | Verify the offline source revision and package mirrors. Use the independent workstation for Ansible and copied-state Terraform. |
| Tailscale device identities lost | Use the independent local console and restricted management LAN, recover tailnet admin access externally, and create new least-privilege identities under approval. Hosted coordination, relays and device authorization require connectivity. |
| Cloudflare credentials lost | Retrieve account recovery and MFA through independent custody. Revalidate Free-only features, DNS, TLS, Tunnel and registrar access before promotion. Edge changes require authenticated Internet access. |
| Automation workstation lost | Boot a separate workstation, verify the independently held manifest and source hashes, restore tools, recover only the scoped credentials for the current operation and establish pinned SSH from console. |

For a disposable reconstruction, require the cold-cache and Canada restore
gates first. Start from an empty site and image store. Track elapsed ISO
installation, first boot and management configuration, artifact transfer
and restore, then acceptance as distinct timestamps. Rehearse with the
normal runner and credentials unavailable. Require proof of an isolated
writer and a verified restore before any activation review.
