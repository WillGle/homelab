# Compute architecture

**Purpose and scope.** Owns placement policy, survivor capacity, specialization and quorum boundaries. Guest allocations and usage are in [workload inventory](../reference/workloads.md). See [cluster evidence](../reference/hypervisors.md), [hardware](../reference/hardware.md) and [compute ADRs](../decisions/ADR-002-compute.md).

## Compute and workload placement

**Current · physical placement and compute role.** Containment indicates placement. Solid arrows fold the shared ingress service into the production path. The GPU node's configured workload is UNKNOWN.

```mermaid
flowchart LR
    subgraph VN["Vietnam"]
        subgraph M["Mini · general-purpose compute"]
            G["100 · gateway"] --> P["108 · OpenBranch production"]
            S["106 · staging"]
            A["102 · CI and 103 · metrics"]
            B["105 · home automation"]
            C["101 · research and 104 · media, stopped"]
        end
        subgraph R["Ryzen · recovery compute"]
            T["107 · stopped restore check"]
        end
        GPU["On-demand GPU · documented"]
    end
    subgraph CA["Canada"]
        L["Lenovo · no guests"]
    end
```

## HA and quorum topology

**Current and PROPOSED · voting and fencing.** Views are separated below. A dotted connection is a candidate quorum/fencing interaction. Canada can host a candidate witness service if ADR evidence supports it. Canada is outside Vietnam's proposed Corosync membership.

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
    subgraph P["PROPOSED · local failover only"]
        subgraph PV["Vietnam Corosync members"]
            PM["Mini · 1 voter"]
            PR["Ryzen · 1 voter"]
            PF["Watchdog fencing and survivor recovery"]
            PM -.->|"LAN heartbeat"| PR
            PM -.-> PF
            PR -.-> PF
        end
        Q["QDevice vote via qnetd · candidate independent local host or Lenovo in Canada"]
        PM -.-> Q
        PR -.-> Q
    end
```

With a typical three-vote configuration, two votes are required. One surviving host without the witness can lose quorum. A witness supplies arbitration and zero workload capacity. Verify vote assignment, fencing and resource restart under host loss, witness loss and partitions before automatic recovery.

**Capacity gate.** Gateway plus production currently reserve 8 GiB of RAM in guest configuration, above Ryzen's usable host capacity before host overhead. This rules out promising recovery at current allocations. Sampled usage is far below configured caps but covers a short window. Measure CPU, peak memory, disk I/O, restore staging space and cold-start load. Reserve survivor capacity before moving staging or CI. Validate exclusive writers and public ingress after a restore. Keep GPU jobs independently schedulable and exclude that node from always-on voting and spare capacity.
