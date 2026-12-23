# Configuration drift

On 23 December 2026, the first VN plan proposed clearing the DNS domain
on CT 100. The Proxmox API and Terraform state both stored a single
space. The guest had no search suffix. The VN configuration now preserves
that space. A second full VN plan with a private state copy and verified
Mini CA returned no changes. No apply ran. VN rejects disabled TLS
verification.

**Purpose and scope.** Owns discrepancies between desired Git configuration, Terraform ownership and observed execution. **VERIFIED** comparison of [Terraform HCL](https://github.com/WillGle/homelab/blob/main/infra/terraform/stacks/vn/main.tf), local state serial 46, [Ansible inventory](https://github.com/WillGle/homelab/blob/main/infra/inventory/hosts.yml) and Proxmox API config/status on 2026-11-29 at 05:04 UTC. Runtime allocation and ownership coverage belong to [workload inventory](workloads.md).

| VMID | Desired and state | Runtime evidence | Operational implication |
|---|---|---|---|
| 106 | Operator-owned. Candidate HCL is inactive and no state address exists | Running staging, DHCP, disabled at boot | The 0.124.0 copied-state plan verified a no-change import. The production provider transition and import require separate approvals. See the [rehearsal](../how-to/terraform-migration.md#openbranch-adoption-rehearsal) |
| 108 | Operator-owned. Candidate HCL is inactive and no state address exists | Running production and origin unit, DHCP, enabled at boot | The 0.124.0 copied-state plan verified a no-change import. The capture play manages backup. Lifecycle and runtime reconciliation remain gated |
| 107 | Absent from this Terraform scope and Ansible | Stopped isolated restore guest on Ryzen | Record whether it is an ephemeral rehearsal artifact or a maintained recovery resource |
| 104 | HCL/state have `started=true`. HCL ignores mount changes. State records `/music` as a host bind mount | Stopped. `/music` is now a managed thin volume with backup flag | Record actual placement and restore needs before changing mounts. Inventory IP is unconfirmed |
| 100, 102, 103 | Config and state track these resources | Guest identity, CPU, RAM, root storage and running state align in the scoped comparison | Guest app configuration and lease policy still require independent validation |

Treat the HCL storage tier map as intent and use the storage inventory to verify activation. 102 and 103 matched the legacy Ansible guest endpoints via observed DHCP leases. No reservation evidence was collected. Both PVE versions and package sources differ. The checked-out IaC does not declare the hypervisor cluster or upstream network configuration.

VMID 105 was retired on 2026-11-29 by a separately authorized targeted Terraform plan. The plan removed one managed guest and advanced local state from serial 46 to 48. Proxmox confirmed guest and system disk removal. The other managed state objects compared equal. The retired service's route was also removed from the [gateway configuration](../concepts/services.md).

VMID 101 was retired on 2026-11-29 by a separate targeted Terraform plan after verifying that OpenBranch production runs on VMID 108. The nine originals in the verified cutover archive matched the live files byte-for-byte and all nine checksums were present in production PostgreSQL. Terraform removed only 101 and advanced local state from serial 48 to 50. The legacy host bind data remains outside the guest retirement.

The baseline comparison used local state reads and API GETs. The [verified plan comparison](../how-to/terraform-migration.md) records exact provider actions. [Change preflight](../how-to/provisioning.md)

**2026-12-10 runtime refresh (ownership rows unchanged).** API recheck
showed 104 running, consistent with HCL `started=true` and with `/music`
present as a managed thin volume with the backup flag in guest config,
and 106 stopped; 100, 102, 103 and 108 remained running and 107 remained
stopped. Live DHCP lease and reservation evidence was still not collected
in this refresh, so 104's inventory IP remains unconfirmed. Runtime
allocation detail is in [workloads](workloads.md).
