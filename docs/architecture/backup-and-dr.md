# Backup and disaster recovery

**Purpose and scope.** Owns recovery-point contents, retention, copy boundaries and DR strategy. **VERIFIED** archive presence and adjacent SHA-256 checks on 2026-11-29 about 05:06 UTC. **DOCUMENTED** prior rehearsal. Canada recovery remains **PROPOSED**. See [restore procedure](../operations/recovery.md), [storage inventory](../inventory/storage.md) and [protection ADR](../decisions/ADR-006-protection.md).

## Backup and disaster recovery flow

**Current and proposed · copy, retention and restore boundaries.** Solid arrows show the historical manual copy. The labeled rehearsal is documented. Dotted arrows mark proposed independent copies or restores.

```mermaid
flowchart LR
    subgraph VN["Vietnam"]
        subgraph M["Mini · production source"]
            P["OpenBranch PostgreSQL and originals"]
            I["Ingress and workload configuration"]
        end
        subgraph R["Ryzen · local failure boundary"]
            B["Manual archives · host SSD"]
            X["107 · isolated rehearsal, stopped"]
            R1["Proposed versioned retention"]
            B -->|"Rehearsal documented"| X
        end
        P -->|"Historical pre-launch export"| B
        P -.-> R1
        I -.-> R1
    end
    subgraph CA["Canada · independent site"]
        subgraph L["Lenovo"]
            C["Proposed encrypted versioned copy"]
            D["Proposed isolated restore"]
            C -.-> D
        end
    end
    R1 -.->|"Approved off-site transfer"| C
    R1 -.-> O["Selected offline copy · proposed"]
    D -.->|"Validate before public cutover"| E["Production ingress"]
```

| Recovery point on Ryzen | Evidence | Recovery confidence |
|---|---|---|
| Staging archive, 2026-11-28 19:16:31 UTC, ~917 MiB | SHA-256 matched. DOCUMENTED isolated staging restore into 107 and web/data checks | Rehearsal duration and retained run logs UNKNOWN |
| Production pre-launch archive, 2026-11-28 19:28:12 UTC, ~2.13 MiB | SHA-256 matched. Archive lists PostgreSQL dump, originals archive and manifest. DOCUMENTED test DB restore and comparison of nine originals | ~9h38m old at discovery, before live production writes. No current measured RPO or end-to-end production RTO |

No Proxmox backup jobs were configured in the queried APIs. No OpenBranch backup-specific systemd timer was identified on the production guest. A filename-only scan of host and production cron/systemd locations for common backup commands identified no backup job. Alternative schedulers, scripts, wrappers and external jobs remain UNKNOWN. A current scheduled production point, independent Canada copy, gateway restore and tested off-site retention are UNKNOWN. Mini's inactive backup datastore has a pruning policy in configuration and is currently unmounted.

Capture a write-consistent point containing PostgreSQL and the corresponding originals, plus a manifest, release identity, IaC/config references and an independent credential recovery path. Include required host bind-mounted data explicitly. Verify integrity and restore it in isolation. Separate backup creation, read/restore and deletion permissions. Define at least one independent version history resistant to host failure and mistaken deletion. Approve data scope, encryption, key recovery, retention and deletion obligations before copying customer data to Canada.

The OpenBranch stable release decision TD-08 defines off-host backup, RPO ≤24h, RTO ≤8h and 30-day rolling retention for that workload. The source is the separate OpenBranch repository's `docs/releases/STABLE-001-decisions.md`, inspected 2026-11-29. These are workload requirements. More stringent high-availability budgets require separate approval and rehearsal.
