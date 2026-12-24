# Backup and disaster recovery

**Purpose and scope.** Owns point contents, retention, copy boundaries and DR.
The latest verified production dump started on 2026-12-22 at 21:37:34 UTC.
Canada copy and recovery are **BLOCKED_APPROVAL**. See the
[backup and restore procedure](../how-to/recovery.md#backup-and-isolated-restore),
[storage inventory](../reference/storage.md) and
[protection ADR](../decisions/ADR-006-protection.md).

## Backup and disaster recovery flow

**Current and proposed · copy, retention and restore boundaries.** Solid
arrows show observed capture or historical copies. Dotted arrows mark pending
retention changes, off-site copy and promotion.

```mermaid
flowchart LR
    subgraph VN["Vietnam"]
        subgraph M["Mini · production source"]
            P["Production PostgreSQL and data"]
            I["Ingress and workload configuration"]
        end
        subgraph R["Ryzen · local failure boundary"]
            B["Verified and historical points · host SSD"]
            X["107 · isolated rehearsal, stopped"]
            R1["Proposed versioned retention"]
            B -->|"Rehearsal documented"| X
        end
        P -->|"Daily restricted capture"| B
        I --> B
        P --> A["Operator receiver · verified point"]
        I --> A
        B -->|"Verified restore test"| A
        A -.-> R1
    end
    subgraph CA["Canada · independent site"]
        subgraph L["Lenovo"]
            C["Encrypted versioned copy<br/>Packaging verified · transfer BLOCKED_APPROVAL"]
            D["Isolated restore<br/>BLOCKED_APPROVAL"]
            C -.-> D
        end
    end
    A -.->|"Sealed package, bounded approved transfer"| C
    R1 -.-> O["Selected offline copy · proposed"]
    D -.->|"Validate before public cutover"| E["Production ingress"]
```

| Recovery point on Ryzen | Evidence | Recovery confidence |
|---|---|---|
| Staging archive, 2026-11-28 19:16:31 UTC, ~917 MiB | SHA-256 matched. DOCUMENTED isolated staging restore into 107 and workload/data checks | Rehearsal duration and retained run logs UNKNOWN |
| Production pre-launch archive, 2026-11-28 19:28:12 UTC, ~2.13 MiB | SHA-256 matched. Archive lists PostgreSQL dump, data archive and manifest. DOCUMENTED test database restore and comparison of nine files | ~9h38m old at discovery, before live production writes. No current measured RPO or end-to-end production RTO |
| Production point, 2026-11-29 14:07:58 UTC dump start, ~2.7 MiB | Nine artifact digests, 10 active PostgreSQL file references and all 10 files verified. Ryzen copy passed nine checksum checks. All three standalone OCI archives match the running manifest IDs | Local isolated restore passed in 4 seconds after prerequisites resolved. The point was 17m36s old at rehearsal start. Site RTO and RPO remain unmeasured |

No Proxmox backup jobs were configured on the three hosts. Mini's two
unmounted datastores are already configured with `is_mountpoint 1`. The
workload capture independently validates its expected filesystem, free
space and a maximum of 30 saved points. Retention deletion is a separate
operator action. Protect a known-good point before pruning. Ryzen uses a
systemd timer and a restricted key to capture at 02:15 Vietnam time.
The first successful run on 23 December passed an isolated restore.
Gateway archive restore and Canada version history remain untested.

### Scheduled restore checkpoint · 2026-12-24

**FAILED checkpoint · preserved for follow-up.** Ryzen's 02:15 Vietnam time
capture on 2026-12-24 produced and verified
`openbranch-prod-20261223T191514213779327Z` (nine artifacts, nine active
file references, nine originals; 14.08 hours old when checked). CT 107
remained stopped. The operator workstation's local `backups/current` still
points to the 2026-12-22 point: the restore timer caught up on wake at 16:19
Vietnam time, SSH to Ryzen returned exit status 255, and local verification
then rejected the old point at 35.71 hours old. The failed service and logs
were preserved without changing shared production infrastructure or
promoting a point.

The P0 journal has a 57,453-second gap between 2026-12-23 17:22:22 UTC and
2026-12-24 09:19:55 UTC. Sampling resumed healthy on all three nodes at the
end of that gap; the new continuous window starts there, with the earliest
24-hour window ending 2026-12-25 09:19:55 UTC. A separately approved
follow-up must verify and promote the Ryzen point locally while the network
is ready, rerun the scheduled checker, and review the timer and SSH retry
behavior.

**Operator decision · 2026-12-11.** Periodic off-site backups will be
received on the Lenovo node in Canada, which is designated the monitoring
and disaster-recovery node. The node was rebuilt from scratch (packages and
networking); the receiver setup trialled on 2026-12-11 was then removed
again at the operator's request — no receiver, prune timer or seeded copy
remains on the node, and no sync timer was installed on the workstation.
The Canada copy remains **BLOCKED_APPROVAL** as labeled above until the
operator re-approves it; encryption, key custody, retention and transfer
scheduling would still have to be implemented and verified first.

Capture a write-consistent point containing PostgreSQL and the corresponding
data files, plus a manifest, release identity, IaC/config references and an
independent credential recovery path. Include required host bind-mounted
data explicitly. Verify integrity and restore it in isolation. Separate
backup creation, read/restore and deletion permissions. Define at least one
independent version history resistant to host failure and mistaken
deletion. Approve data scope, encryption, key recovery, retention and
deletion obligations before copying data to Canada.

The production workload backup requirement defines off-host backup,
RPO ≤24h, RTO ≤8h and 30-day rolling retention. These are workload
requirements. More stringent high-availability budgets require separate
approval and rehearsal.
