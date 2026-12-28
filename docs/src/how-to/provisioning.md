# Provisioning and maintenance

For host work, jump to [network changes](#reconcile-a-proxmox-node-network), [installation](#provision-one-bare-metal-candidate) or [replacement](#enroll-or-replace-a-node).

## Review and configure a guest

```mermaid
flowchart LR
    Inventory["Canonical identity and placement"] --> Review["Review guest, ownership and recovery"]
    Review --> Plan["Scoped plan · private inputs and state"]
    Plan --> Gate{"Expected actions approved?"}
    Gate -->|no| Reconcile["Reconcile and replan"]
    Gate -.->|approved change| PVE["Provision guest using Terraform"]
    PVE -.-> Config["Configure approved guest with Ansible"]
    Config --> Verify["Verify service and backups in Proxmox and externally"]
    Verify --> Record["Record change and recovery evidence"]
```

Solid arrows describe review and verification. Dashed arrows require separately
authorized production changes.

1. Identify the guest, host, purpose and data dependencies in the [workload
   reference](../reference/workloads.md). Verify state ownership and backup
   readiness. Follow the [migration procedure](terraform-migration.md) for
   existing state. Review guest starts and DNS changes before applying a broader plan.
2. Use `just plan vn /absolute/path/to/state /absolute/path/to/variables.tfvars`
   to review provisions or updates. Exit 2 means changes were found. Review
   each action before authorizing execution in the approved root.
3. After separately approving a configuration change, run
   `just configure vn <guest> baseline <private-connections>` or select
   `docker` for a Docker-group guest. These recipes target one declared guest and check its remote hostname before changes.
   Verify the SSH host key and confirm the playbook with `--list-hosts`
   when preparing an equivalent direct invocation.
4. Check the guest and services in the Proxmox Web UI, verify routing and
   health externally and record operator, commit, affected guest, timestamps
   and recovery point. Use a fresh plan or the [recovery runbook](recovery.md)
   for rollback after writes or schema changes.

## Reconcile a Proxmox node network

Use the [connection inventory example](https://github.com/WillGle/homelab/blob/main/infra/inventory/connection.example.yml)
to prepare a private overlay with a verified SSH endpoint, the expected
`nic0` MAC, DNS settings and any static CIDR and gateway. Keep these
values and SSH host-key fingerprints in protected recovery records. For
a replacement, record its new MAC and pin the intended physical port to
`nic0` using the Proxmox installer or its interface pinning tool at the
console. Check the new host key through the console before connecting.

The [canonical inventory](https://github.com/WillGle/homelab/blob/main/infra/inventory/hosts.yml) selects
`vmbr0` over `nic0` with IPv4 DHCP on Mini, static IPv4 on Ryzen and
static IPv6 on Lenovo. Mini gets its resolver settings from the LAN DHCP
server, which must advertise the expected search domain and nameservers.
Ansible manages the static nodes' resolver files. Tailnet enrollment and
ACLs, upstream router settings and guest networking are separate inputs
to recovery.

### Preview network changes

```sh
just check-network vn pve-mini /private/node-connections.json
just check-network vn pve-hp-ryzen /private/node-connections.json
just check-network ca pve-lenovo-m920q /private/node-connections.json
```

The check parses the proposed interfaces with ifupdown2 and inspects the
running bridge, default route, DNS, Tailscale and Proxmox services. Review
each reported file change before applying. Proxmox GUI edits staged in
`/etc/network/interfaces.new` must be resolved first.

### Apply one node at a time

With console access available, run
`just configure-network <site> <node> <private-connections>` for one
node at a time. The play saves changed files under `/var/tmp/plank-network.*`,
arms a three-minute rollback timer and verifies a fresh SSH session and
running network before canceling the timer. If SSH drops, wait for
rollback and check the console before retrying. Run the check again
afterwards and confirm that it reports zero changes.

## Provision one bare-metal candidate

**IMPLEMENTED · operator-gated native installer.** Use an isolated staging
network and a physical or independently trusted console. Register a unique
candidate hostname under `vn_candidates` or `ca_candidates` in canonical
inventory, with `hardware_lifecycle: candidate`, an empty
`hardware_placement`, the site as `hardware_failure_domain`, and the
intended `hardware_role`. The candidate can inherit its role before it
inherits placement. Leave deployed names, placement and Terraform addresses
as they are until acceptance. The on-demand GPU node is outside this workflow.

### Record the hardware

In a mode-0700 directory outside any Git checkout, copy the synthetic
[profile](https://github.com/WillGle/homelab/blob/main/infra/bootstrap/profile.example.toml) and use mode 0600
for every input. From trusted inspection, record the target DMI product
UUID, boot-only disk WWN or serial, transport and management NIC MAC.
Record CPU/VT support, available cores/RAM, negotiated speed, workload
disks and backend, GPU/IOMMU and verified console access in the protected
inventory evidence when the role needs them. The inventory profile covers
the inputs used in installation.

### Reserve the identity

Supply a JSON array of existing identities with `node`, `address` and
`hardware_id` per host, covering deployed Proxmox nodes on both sites and
any concurrently approved candidates. Recheck live cluster nodes, DNS,
address reservations, the management segment and competing work windows
before releasing the answer. Reserve the hostname and address. A stale
export or incomplete reservation review blocks installation. For a
same-name rebuild, fence the predecessor and retire its identity from the
live roster under the approved recovery procedure before registration.

### Prepare credentials and installation media

Create a dedicated, passphrase-protected Ed25519 SSH identity and a unique
high-entropy temporary console password. In `credentials.toml` set
`bootstrap_ssh_key` to the bare public key and `root_password_hash` to the
yescrypt hash of the temporary console password. Store the
password and private SSH key separately. Restrict access to the staging
network and remove the bootstrap key after the steady-state management
key has been installed and independently tested. Retire the temporary
password through the approved credential procedure.

```sh
just validate-profile /private/profile.toml /private/existing-identities.json
just bootstrap-iso /private/profile.toml /private/existing-identities.json \
  /private/credentials.toml /private/proxmox-ve_9.2-1.iso /private/bundles
```

The tooling pins x86-64 PVE ISO 9.2-1 and the assistant package 9.2.9, verifies
the published ISO SHA-256, validates the answer with the native assistant,
and writes a private bundle and digest manifest. Keep the generated ISO and
answer outside Git. The recipe prepares an ISO file. The native tool may
generate different ISO metadata between builds, so use the manifest from the
exact bundle being installed. PVE 8.2 introduced automation, 8.3 introduced
custom partition labels, hashed root passwords and first-boot hooks, and
8.4 added kebab-case keys. All currently recorded hosts run PVE 9.2, but
their installed manager versions do not identify their original media or
test a new join. Re-evaluate the pin and rehearse before using a different
installer release. [Official guide](https://pve.proxmox.com/wiki/Automated_Installation) · [Proxmox checksums](https://enterprise.proxmox.com/iso/SHA256SUMS)

```mermaid
flowchart LR
    Profile["Register candidate and reserve identity"] --> Prepare["Validate and prepare private bundle"]
    Prepare --> Boot["Approved console boot in debug mode"]
    Boot --> Gate{"Exact, blank boot disk<br/>DMI and NIC match?"}
    Gate -->|no| Stop["Leave answer unavailable"]
    Gate -->|yes| Ram["Release answer into installer RAM"]
    Ram --> Native["Native install and first boot"]
    Native --> Trust["Verify SSH key at console"]
    Trust --> Config["Ansible candidate checks and SSH"]
    Config --> Enroll["Review standalone or same-site enrollment"]
```

### Install from the console

After explicit approval for the specific media write and target install:

1. Disconnect workload disks and backup devices. Leave only the authorized,
   blank boot disk and read-only installation sources. Verify the bundle
   with `sha256sum -c SHA256SUMS`. Provide `arm-target`, `match-devices.pl`
   and `answer.toml` on a separate protected read-only source with a label
   such as `plank-bundle`. The ISO contains the first-boot hook. Keep the
   answer source with the operator.
2. Select the automated install entry and append `proxmox-debug` to the
   kernel arguments. At the pre-installation debug shell, mount the bundle
   source read-only and run:
   ```sh
   /usr/bin/proxmox-low-level-installer dump-env
   /usr/bin/proxmox-low-level-installer dump-udev
   sh /mnt/private/arm-target /mnt/private/answer.toml
   ```
   The script checks the native candidate list, DMI UUID, unique disk and
   NIC filter matches, disk transport, removable and mounted status, other
   writable internal disks, partitions and on-disk signatures. It brings
   up only the verified candidate NIC in the installer to check carrier. It releases the answer into
   a RAM mount only on success. Leave drive and NIC topology fixed from
   this point through installation. Exit the debug shell to continue after
   the checks pass. Withhold the answer and power off on failure. Booting
   with the deliberately unused partition label requires a successful
   RAM handoff for the documented installation path.
3. Unmount approved media before booting the installed system. First boot
   checks the expected node and DMI UUID, fresh installed host identity,
   SSH key material, `vmbr0` address, default route, resolver and gateway
   reachability. The result marker and host fingerprint are root-only.
   Read the host public key and fingerprint at the trusted console
   (`/etc/ssh/ssh_host_ed25519_key.pub`, `/var/lib/plank-bootstrap/host-key`).
   Copy only the key type and base64 key to the private `host-key.pub`.
   Confirm the fingerprint via the trusted channel before connecting.
4. Load the dedicated identity into your SSH agent and run the candidate
   checks before applying the host-local SSH drop-in. Run
   configuration twice in the lab and check that the second application
   reports zero changes. Test a new SSH session using the pinned host key.
   ```sh
   ssh-add /private/bootstrap-ed25519
   just validate-node /private/profile.toml /private/existing-identities.json \
     /private/host-key.pub /private/bootstrap-ed25519
   just bootstrap-node /private/profile.toml /private/existing-identities.json \
     /private/host-key.pub /private/bootstrap-ed25519
   ```

### Handle an interrupted installation

For an interrupted installation, inspect the console and disk state. The
RAM answer expires with the boot. A partially installed disk will fail blank
disk checks on retry. Reuse requires a separately approved disposition
of that exact disk. For a failed first boot inspect
`journalctl -u proxmox-first-boot.service` at the console, fix the isolated
dependency and restart `proxmox-first-boot.service`. It publishes readiness
only after success. After success the native service clears its pending flag.
If validation or Ansible fails, hold the candidate outside placement and
recheck against the same profile and trusted host key.

The play verifies time synchronization, installed PVE version and an empty
standalone node before applying SSH configuration. DNS and the first bridge
come from the installer. Package repositories and versions, Tailscale
enrollment, additional bridges/VLANs, storage, mounts, telemetry and backup
prerequisites remain operator-reviewed per site. Assess local link/VLAN and
storage support in the references before assigning ownership. Use a narrowly
scoped Tailscale key on an approved management tag and test ACLs from the
independent operator host before relying on it. Cluster-owned `/etc/pve`
configuration is reconciled through supported Proxmox procedures.

### What the installation test proved

**VERIFIED · 2026-11-30 disposable installation.** The official assistant
validated the answer and rendered a checksum-verified ISO from pinned stock
media. An unarmed VM reached the native fetcher and aborted with no answer.
A separate VM with two SATA disks reporting the same serial was rejected,
and the RAM answer directory remained empty. The armed VM passed the
console gate and reached the post-installation shell
in under three minutes. The virtual disk was then booted via SATA for
SeaBIOS, which had no NVMe boot entry. The native first-boot unit was active,
the readiness marker was present, and SSH accepted the key pinned from
the independent installer console. After the guest synchronized to a
controller-supplied lab time source, the read-only Ansible check passed.
The first reconciliation installed the drop-in and reloaded SSH. The
second reconciliation had zero changes. This used only disposable virtual
disks and loopback management.

## Enroll or replace a node

**PARTIAL · executable candidate checks and operator-run native procedure.**
Capture each gate in a private change record. Name the site, target,
predecessor, desired role, protection point and explicit approver.

```mermaid
flowchart LR
    Valid["Candidate identity, bootstrap and SSH verified"] --> Path{"Enrollment path"}
    Path -->|standalone| Local["Keep host configuration local"]
    Path -->|same-site member| Peer["Check peer health, votes and storage"]
    Peer --> Join["Approved native add against trusted peer"]
    Join --> Sync["Verify pmxcfs membership and quorum"]
    Local --> Gate["Review placement eligibility"]
    Sync --> Gate
```

| Path | Operator action and stop condition |
|---|---|
| New standalone | Run `validate-node`, verify direct independent management and leave Corosync unconfigured. Record the node and approved role. Canada stays independent. |
| New same-site member | Use a trusted existing member to check `pvecm status`, `pvecm nodes`, `pvecm qdevice status` where configured, and corroborate with the Web UI. Verify version/package compatibility, bidirectional low-latency dedicated Corosync transport, DNS, MTU, time, votes after join and after a survivor failure, peer API certificate fingerprint, and accessible storage and bridges. Inspect `pvesm status` and `/etc/pve/storage.cfg` read-only and confirm node restrictions and storage IDs. The candidate must pass `validate-node` immediately before joining and contain no guests or prior cluster configuration. Check VMIDs across API scopes. With explicit approval, use the candidate Web UI **Datacenter → Cluster → Join Cluster** and the verified same-site member's join information. Joining may replace local `/etc/pve` contents. Check synced node list, quorum and expected votes from both sides before granting placement. |
| Planned healthy replacement | Register a fresh name with the same role. Verify available CPU/RAM, virtualization, shutdown/restart budget, link, storage and backups. Provision and reconcile, then enroll if approved. Evacuate under a separate workload migration approval. Verify service acceptance before asking for retirement approval. |
| Failed member replacement | Fence the old node, storage access, ingress and application writer first. Verify quorum from the surviving side. Hold on lost quorum or conflicting identity. Review failed-member removal separately and enroll a clean candidate using the approved join above. Recover data and workloads in isolation using the [recovery runbook](recovery.md). |
| Lost site | Reconstruct an independent scope from the kit and validated backups. Establish management first. Build a fresh same-site cluster only if approved and needed. Resolve old identities and state before recovery or activation. |

Canada never joins a Vietnam cluster. Keep the accelerated worker out of
vote and required capacity calculations. A change to QDevice or cluster
membership needs separate approval. Membership material and node identity
come from native enrollment. If joining fails, stop and collect read-only
cluster status on both sides. Keep the candidate empty and out of placement
until an approved recovery or clean rebuild.

```mermaid
flowchart TB
    E["Replacement needed"] --> H{"Predecessor healthy?"}
    H -->|yes| M["Review native migration or backup restore"]
    H -->|no| F["Fence predecessor, storage and writer"]
    F --> R["Restore exact workload and data in isolation"]
    M --> V["Validate service, ingress and reviewed state plan"]
    R --> V
    V --> A["Approve activation where needed"]
    A --> D["Approve retirement after dependency review"]
```

### Planned evacuation

For **planned evacuation**, compare QEMU machine/CPU models, CPU flags and
vendors, passthrough, storage and live-migration support before choosing
online or offline migration. For LXC, inspect mount points, bind mounts,
device mappings, UID/GID and downtime needs. If migration is unsuitable,
verify a fresh backup and use offline restoration with the canonical VMID
where safe. Record guest, storage, mount, NIC and ingress identity before
and after. Approve moves individually. Test the application's reads,
controlled writes, worker and public ingress before state reconciliation
and retirement.

### Recovery after a failure

For **failed recovery**, record fence evidence, latest usable point,
capacity and independent credential retrieval. Restore exact image
identities, PostgreSQL, originals, gateway and runtime configuration in
isolation. Validate reads, a controlled write and worker activity. Activate
one writer and switch ingress only with explicit approval after fencing
and recovery checks. Treat cluster membership and data consistency as
independent checks.

### Verify the move before retirement

After either native move or restore, follow [Terraform reconciliation](terraform-migration.md#hardware-replacement-reconciliation).
Review the old host for guests, storage/snapshots, backups, gateway/relay,
DNS/Tailnet routes, runners, tokens, monitoring and vote dependencies.
Retain recoverable data until acceptance and explicit retirement approval.
