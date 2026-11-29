# Configuration drift

**Purpose and scope.** Owns discrepancies between desired Git configuration, Terraform ownership and observed execution. **VERIFIED** comparison of [Terraform HCL](https://github.com/WillGle/homelab/blob/main/infra/terraform/stacks/vn/main.tf), local state serial 46, [Ansible inventory](https://github.com/WillGle/homelab/blob/main/infra/inventory/hosts.yml) and Proxmox API config/status on 2026-11-29 at 05:04 UTC. Runtime allocation and ownership coverage belong to [workload inventory](workloads.md).

| VMID | Desired and state | Runtime evidence | Operational implication |
|---|---|---|---|
| 105 | Resource removed from HCL in `d28b982`. Existing object remains tracked in local state | Running Home Assistant and MQTT | The refreshed plan proposes destruction. Decide service disposition and verify recovery before any plan can be approved for execution |
| 106 | Absent from HCL and state, and from Ansible | Running staging, DHCP, disabled at boot | Existing guest lifecycle and configuration lack repository ownership. Define ownership and boot policy before adoption |
| 108 | Absent from HCL and state, and from Ansible | Running production and origin unit, DHCP, enabled at boot | Production lifecycle, configuration, ingress unit and stateful deployment need explicit ownership and protected adoption |
| 107 | Absent from this Terraform scope and Ansible | Stopped isolated restore guest on Ryzen | Record whether it is an ephemeral rehearsal artifact or a maintained recovery resource |
| 101 | HCL/state have `started=true`. `mount_point` is ignored and state contains a host bind mount beyond the declared database mount | Stopped, with bind mount present in guest config and datastore inactive | Confirm research service intent and preserve its independent dataset before ensuring started state or changing ownership |
| 104 | HCL/state have `started=true`. HCL ignores mount changes. State records `/music` as a host bind mount | Stopped. `/music` is now a managed thin volume with backup flag | Record actual placement and restore needs before changing mounts. Inventory IP is unconfirmed |
| 100, 102, 103 | Config and state track these resources | Guest identity, CPU, RAM, root storage and running state align in the scoped comparison | Guest app configuration and lease policy still require independent validation |

Treat the HCL storage tier map as intent and use the storage inventory to verify activation. 102 and 103 matched the legacy Ansible guest endpoints via observed DHCP leases. No reservation evidence was collected. Both PVE versions and package sources differ. The checked-out IaC does not declare the hypervisor cluster or upstream network configuration.

The comparison used local state reads and API GETs. The [verified plan comparison](../how-to/terraform-migration.md) records exact provider actions. [Change preflight](../how-to/provisioning.md)
