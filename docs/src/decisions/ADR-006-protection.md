# ADR-006 · Backup server, independent monitoring and Canada standby

See the [December backup schedule](../concepts/backup-and-dr.md#scheduled-backups-on-ryzen) for changes since this decision.

**VERIFIED manual off-host VN data point and Canada public read
probe.** Scheduling, encrypted geographic copies, independent alert delivery
and the standby tier remain gated.

## Why this matters

Protect production data and detect failure of the site that currently hosts both production and its monitoring. [Backup evidence](../concepts/backup-and-dr.md) · [Observability evidence](../concepts/observability.md)

## Evidence

The 2026-11-29 production capture matched 10
database file references and has a second, checksum-verified copy on Ryzen.
Lenovo has 59 GiB free on the system filesystem and 141 GiB thin available
on the same SSD. Native IPv6 works for bounded external probes from the host.
The mounted Lenovo system disk can fit a bounded pilot copy, but growth,
independent device capacity, guest networking and long-term retention need
validation. Approve transfer scope and key custody first.

## Options

| Alternative | Trade-offs and consequences |
|---|---|
| Application archive with independent versioned destination | Directly protects database/originals consistency. Needs retention, integrity, monitoring and independent credential controls |
| PBS on Ryzen | Could protect Proxmox guests off Mini. Storage on the same Ryzen SSD as recovery has a shared failure domain and limited space |
| PBS on Lenovo or separate datastore | Provides site independence if capacity, verification, retention and restore fit. One Canada disk can still be a common failure for both backup and restored compute |
| Monitoring on Mini, Lenovo or external service | Mini collects internal metrics but fails with production. Lenovo can verify outside-in and notify independently. A third-party service adds dependency and access scope |
| Cold, warm or hot Canada standby | Cold uses fewer resources and requires restore on failure. Warm can reduce setup time if kept current. Hot needs proven replication, automated routing, data readiness, fencing, operator coverage and tested failback |

## When to review this choice

Measure data growth, retain/recover workspace, backup age, restore time and notification delivery during Vietnam loss. Evaluate PBS and cold/warm/hot using those measurements and approved service and data objectives. Geographic standby must work without access to credentials, DNS or configuration stored only in Vietnam.

The initial Canada recovery review can authorize one encrypted 14:08 UTC
data point plus the separately verified image archives. Use an operator
recovery key held outside Vietnam and a bounded destination with at least
16 GiB of remaining host filesystem headroom if it stores the pilot copy.
Verify the transferred ciphertext checksum, decryption on an isolated
receiver, and retention independence before any scheduler is enabled.
Roll back the pilot by removing only its newly created copy after confirming
the operator and Ryzen copies. Consider a dedicated PBS VM only when
measured growth and isolated restore space fit an approved datastore.
Keep PBS installation off the live hypervisor.

Start with a cold Canada rehearsal. The local 4-second application restore
measures only the data and web process after images are ready. The
2.1 Mb/s bounded transfer sample establishes the tested rate. Warm standby
would need a measured asynchronous refresh interval, safe write isolation
and enough reserved resources. Hot standby remains blocked by unverified
capacity, fencing, routing, and single-writer promotion and failback.
