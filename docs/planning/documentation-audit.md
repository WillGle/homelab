# Documentation ownership audit

**Purpose and scope.** Record the pre-refactor audit and disposition for every Markdown document at `08c098d`. The destinations below own the retained content. [Operator index](../README.md) links to the current owners.

| Original path | Purpose | Domain | Authoritative material retained | Duplication | Conflicting information | Missing information | Outdated information | Action and destination |
|---|---|---|---|---|---|---|---|---|
| `README.md` | Repository entrypoint | Navigation | Repository entrypoints | Topology and placement | Three-node wording obscures fourth physical machine | Source boundaries | Unsafe example plan without a drift gate | REWRITE as [root entrypoint](../../README.md) |
| `docs/README.md` | Docs index | Navigation | Operator navigation | Overview diagram | Used paths and plans visually mixed | Inventory, ADR and procedure navigation | Flat architecture paths | REWRITE as [operator index](../README.md) |
| `docs/platform-architecture.md` | Baseline and target overview | Platform | Site roles and boundaries | Placement, quorum and recovery | Candidate local HA treated as settled target | GPU node and independent Canadian administration | “No guests” snapshot had no collection proof in that page | MOVE + REWRITE as [platform](../architecture/platform.md). MERGE quorum into [compute](../architecture/compute.md) |
| `docs/node-and-workload-placement.md` | Host resources and placement | Compute | Placement constraints | RAM, disks and backup roles | Preferred placement presented beside actual capacity | Per-guest limits, recovery priority, GPU lifecycle | RAM upgrades and workload moves unverified | MERGE into [compute](../architecture/compute.md), [hardware](../inventory/hardware.md), [storage](../inventory/storage.md), [workloads](../inventory/workloads.md) |
| `docs/network-baseline.md` | As-built host network | Network | Dated measurements and methods | Guest, PVE and drift claims | No advertised routes generalized to tailnet-wide behavior | Current policy, jitter and transfer method | Exact WAN addresses and prior point-in-time data | MOVE + REWRITE as [network inventory](../inventory/network.md). MERGE drift into [drift report](configuration-drift.md) |
| `docs/network-and-ingress.md` | Network and ingress paths | Network | Ingress and network boundaries | Edge and overlay across pages | Planned cluster links share diagram with runtime | Actual origin and failure boundary | Recovery procedure mixed with topology | MOVE + REWRITE as [networking](../architecture/networking.md). MERGE origin into [services](../architecture/services.md) |
| `docs/security-architecture.md` | Trust and access | Security | Private management and distinct deploy/backup scopes | Public ingress and deployment graphs | Intended privacy lacks exposure verification | Firewall and upstream controls | Tool additions justified only by workload count | MERGE network trust into [networking](../architecture/networking.md), access into [management](../architecture/management.md), release controls into [deployment](../operations/deployment.md) |
| `docs/storage-architecture.md` | Storage layout and persistence | Storage | Application state and storage independence objectives | Raw devices and backup retention | USB layout presented as available for planned use | Actual partitions, thin allocation and health | Planned RAID/mergerfs devices not mapped | MOVE + REWRITE as [storage design](../architecture/storage.md). MERGE facts into [storage inventory](../inventory/storage.md) |
| `docs/backup-and-recovery-architecture.md` | Data protection and restore | Recovery | Consistency and single-writer requirements | Restore steps and site diagram | One old rehearsal depicted as scheduled/versioned backup | Actual archive, backup age, restore timing | Retention and off-site paths lack verification | MOVE + REWRITE as [backup and DR](../architecture/backup-and-dr.md). MERGE procedure into [recovery](../operations/recovery.md) |
| `docs/observability-architecture.md` | Signals and alerting | Observability | Signal and independent notification design | Probe intent in platform/roadmap | Alerting deployment versus desired configuration unclear | Current collectors, delivery test and failure coverage | Historical deployment statements missing runtime check | MOVE + REWRITE as [observability](../architecture/observability.md) |
| `docs/deployment-architecture.md` | Release workflow | Deployment | Release approval, immutable promotion and verification | Build/deploy trust and roadmap | Proposed staged process resembles an active pipeline | Rollback and automation ownership | Manual release claim lacks current evidence | MERGE into [deployment procedure](../operations/deployment.md) and [management](../architecture/management.md) |
| `roadmap.md` | Milestones | Planning | Dependency and acceptance sequencing | Current state and topology | HA/storage technologies assumed before measurements | Gaps tied to evidence and ADR gates | RAM upgrade and moves treated as near-term defaults | MOVE + REWRITE as [roadmap](roadmap.md) |

## Change summary

Rewrote two entrypoints. Moved and rewrote seven paths into their functional owners. Merged three older pages into existing domain destinations and removed their original paths. Git history keeps all twelve originals.

The root and operator index now link to the platform's diagrams. Hardware, datastore, network and guest facts have their own inventory owners. Service traffic is owned separately from host connectivity. Backup policy, incident execution and milestone sequencing each have a single home. The new tree follows those boundaries:

```text
docs/
├── README.md
├── architecture/  Platform, compute, networking, storage, services,
│                  observability, backup/DR, reliability, management
├── inventory/     Hardware, hypervisors, storage, network, workloads
├── decisions/     ADR index and ADR-001 through ADR-006
├── operations/    Discovery, provisioning, deployment, recovery
└── planning/      Documentation audit, drift, gaps, roadmap
```
