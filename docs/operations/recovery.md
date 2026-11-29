# Incident response and recovery

**Purpose and scope.** Owns the operator procedure for triage, local recovery, geographic failover and failback. **PROPOSED** runbook based on the verified path and documented local rehearsal. Execute mutating recovery steps only during an authorized incident or rehearsal. See [failure matrix](../architecture/reliability.md#failure-scenario-matrix) and [backup contract](../architecture/backup-and-dr.md).

1. Record the first bad external sample in UTC. Check public HTTPS from an independent network, then UI/API reachability, the reverse forward, app readiness, PostgreSQL and storage. Establish the affected layer and identify which origin can write.
2. Choose in-place repair when data is intact and the outage permits it. Before restoring or changing ingress, fence the previous writer using independently verified isolation. If control or fencing cannot be confirmed, keep the candidate isolated and escalate.
3. Select a checksum-verified consistent point. Calculate its age at the failure timestamp. Confirm destination capacity, host credentials, archived configuration and access to secrets. Use Ryzen for the local path if capacity is confirmed. Use Canada only with an approved usable copy and independent edge access.
4. Restore into an isolated guest. Verify PostgreSQL restoration, sample originals, application read/write acceptance against isolated data, worker state, application configuration and connector/reverse-forward readiness. Prevent job or email side effects during rehearsal.
5. After verification and explicit cutover, test public HTTPS and expected response from outside the affected site. Confirm a single write-capable origin, observe errors and record elapsed service recovery and recovered point.
6. For rollback before new writes, retain isolation and restore the previous route only to a healthy, verified sole writer. Once the recovery site has accepted writes, freeze or fence it, capture a final consistent transfer, restore and validate Vietnam, then return ingress and check single-writer operation again.

## Production failure and recovery flow

**PROPOSED · incident decision and site boundaries.** All edges are procedural and require validation. Branch labels describe trigger conditions.

```mermaid
flowchart TB
    E["External detection"] --> T["Triage and identify writer"]
    T --> F["Fence prior writer if activating a replacement"]
    F -->|"Local failure, viable survivor"| R
    F -->|"Vietnam lost, approved off-site copy"| C
    subgraph VN["Vietnam site"]
        M["Mini · in-place repair or failback target"]
        R["Ryzen · isolated local restore"]
    end
    subgraph CA["Canada site"]
        C["Lenovo · isolated geographic restore"]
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
