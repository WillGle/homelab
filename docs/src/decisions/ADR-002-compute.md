# ADR-002 · Local quorum and on-demand GPU compute

**HA and witness BLOCKED. GPU boundary ACCEPTED.** Keep the on-demand GPU machine outside required quorum and recovery capacity. Evaluate Vietnam-only HA after capacity, durable addressing, fencing and storage prerequisites are verified.

## Why this matters

Select a local failure response and voting model while maintaining independent geographic recovery. [Compute design](../concepts/compute.md)

## Evidence

The current hosts do not form HA. Ryzen lacked spare memory at the November review. See the [upgrade and remaining checks](../concepts/compute.md#limits-on-automatic-recovery). Vietnam shares L2 and has low sampled LAN RTT. Canada depends on a measured relayed WAN path. [Hypervisor inventory](../reference/hypervisors.md) · [Network inventory](../reference/network.md)

## Options

| Alternative | Trade-offs and consequences |
|---|---|
| Standalone manual restore | Baseline to prove first. Less quorum complexity, longer service recovery and backup-age loss |
| Two Vietnam voters + independent local qnetd | Avoids WAN arbitration dependency, but local witness can share site power, switch or router failure. No suitable witness host confirmed |
| Two Vietnam voters + qnetd in Canada | Independent of VN site power, vulnerable to WAN/DERP loss combined with voter failure. Test actual arbitration, reconnect, fencing and partition cases |
| Three voters using the on-demand GPU node | Predictable majority assumes a third host is operating when needed. Conflicts with the approved on-demand operating model and lacks hardware/runtime evidence |
| Add Lenovo as a third Corosync member | Produces cross-site cluster coupling under current latency, jitter and WAN partitions. Keep geographic recovery independent for this design round |

## When to review this choice

Verify a stable local Corosync link, supported versions, measured N+1 resources, restartable storage and network identities. Exercise each voter and witness failure, combinations, maintenance and split-brain protection. GPU lifecycle alternatives are manual bring-up for jobs, scheduled bring-up, or a separately approved remote wake path. Verify shutdown, workload checkpointing, power, cooling, WOL and any GPU passthrough before automating.

## Further reading

[Proxmox cluster manager and QDevice](https://pve.proxmox.com/pve-docs/chapter-pvecm.html)
