# Compute architecture

**Purpose and scope.** Owns placement policy, survivor capacity, specialization and quorum boundaries. Guest allocations and usage are in [workload inventory](../reference/workloads.md). See [cluster evidence](../reference/hypervisors.md), [hardware](../reference/hardware.md) and [compute ADRs](../decisions/ADR-002-compute.md).

## Compute and workload placement

**VERIFIED · physical placement of running guests on 2026-11-29.**
Containment indicates placement. The GPU node's configured workload is UNKNOWN.

```mermaid
flowchart LR
    subgraph VN["Vietnam"]
        subgraph M["Mini · general-purpose compute"]
            G["100 · gateway"] --> P["108 · OpenBranch production"]
            S["106 · staging"]
            A["102 · CI and 103 · metrics"]
            C["104 · media, stopped"]
        end
        subgraph R["Ryzen · recovery compute"]
            T["107 · stopped restore check"]
        end
        GPU["On-demand GPU · documented"]
    end
    subgraph CA["Canada"]
        L["Lenovo · no guests<br/>On-demand public probe verified"]
    end
```

## HA and quorum topology

**Current and PROPOSED · voting and fencing.** A dotted connection is a
candidate quorum/fencing interaction. Canada is outside Vietnam's proposed
Corosync membership.

```mermaid
flowchart TB
    subgraph C["Current"]
        subgraph CV["Vietnam"]
            CM["Mini · standalone"]
            CR["Ryzen · glework, 1 of 1 votes"]
            CF["No HA resources · watchdog standby"]
            CR --> CF
        end
        subgraph CC["Canada"]
            CL["Lenovo · standalone"]
        end
    end
    subgraph P["Local failover · BLOCKED_DEPENDENCY"]
        subgraph PV["Vietnam Corosync members"]
            PM["Mini · 1 voter"]
            PR["Ryzen · 1 voter"]
            PF["Watchdog fencing and survivor recovery"]
            PM -.->|"LAN heartbeat"| PR
            PM -.-> PF
            PR -.-> PF
        end
        Q["QDevice vote via qnetd · candidate independent local host or Lenovo in Canada"]
        B["Required: RAM headroom, 1 GbE, eligible storage and provider validation"]
        PM -.-> Q
        PR -.-> Q
        B -.-> PF
    end
```

With a typical three-vote configuration, two votes are required. One surviving host without the witness can lose quorum. A witness supplies arbitration and zero workload capacity. Verify vote assignment, fencing and resource restart under host loss, witness loss and partitions before automatic recovery.

**BLOCKED_DEPENDENCY · capacity.** Gateway plus production allocate 8 GiB.
Ryzen saw only 6,863 MiB physical RAM and 4,989 MiB available at the
2026-11-29 sample, before starting a recovery workload. Its day series
had a 4,780 MiB minimum available and 22.7% maximum CPU utilization.
The two guests
peaked at roughly 69 and 376 MiB in available day samples, which do not
bound a cold start or production peaks. Production disk writes reached
105 MiB/s in an individual retained minute average. Test cold-start disk
latency, IOPS and headroom on the actual future storage.

Target at least 16 GiB installed on Ryzen before an N+1 drill. It would
provide room for the 8 GiB guest allocation, the hypervisor, a bounded
restore process and margin. Keep staging and CI outside the initial N+1
budget, and verify memory pressure under concurrent recovery and load.
Keep the on-demand GPU node outside voting and guaranteed spare capacity.
