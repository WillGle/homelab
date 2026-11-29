# ADR-006 · Backup server, independent monitoring and Canada standby

**Decision · PROPOSED versioned off-host backup and independent Canada probe. PBS placement and standby tier BLOCKED.** First prove restore and alert delivery using an authorized consistent copy.

**Purpose, context and problem.** Protect production data and detect failure of the site that currently hosts both production and its monitoring. [Backup evidence](../architecture/backup-and-dr.md) · [Observability evidence](../architecture/observability.md)

**Constraints and evidence.** A local historical restore is documented and archive checksums match. Scheduled production backup, Canada retention and actual site restore timing remain UNKNOWN. Canada native IPv6 verified the public route. Approve data transfer scope and key custody before copying data.

| Alternative | Trade-offs and consequences |
|---|---|
| Application archive with independent versioned destination | Directly protects database/originals consistency. Needs retention, integrity, monitoring and independent credential controls |
| PBS on Ryzen | Could protect Proxmox guests off Mini. Storage on the same Ryzen SSD as recovery has a shared failure domain and limited space |
| PBS on Lenovo or separate datastore | Provides site independence if capacity, verification, retention and restore fit. One Canada disk can still be a common failure for both backup and restored compute |
| Monitoring on Mini, Lenovo or external service | Mini collects internal metrics but fails with production. Lenovo can verify outside-in and notify independently. A third-party service adds dependency and access scope |
| Cold, warm or hot Canada standby | Cold uses fewer resources and requires restore on failure. Warm can reduce setup time if kept current. Hot needs proven replication, automated routing, data readiness, fencing, operator coverage and tested failback |

**Reconsideration.** Measure data growth, retain/recover workspace, backup age, restore time and notification delivery during Vietnam loss. Evaluate PBS and cold/warm/hot using those measurements and approved service and data objectives. Geographic standby must work without access to credentials, DNS or configuration stored only in Vietnam.
