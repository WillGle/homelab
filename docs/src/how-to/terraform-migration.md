# Relocate the VN Terraform root

**Status.** Configuration relocation and plan comparison verified on
2026-11-29. Production state cutover is deferred. The baseline plan proposed deletion of
Home Assistant. VMID 105 was subsequently retired through a separately authorized
targeted plan. VMID 101 was later retired through a separate targeted plan after verifying OpenBranch data migration. Review remaining drift before a broader apply.

## Baseline and comparison

The old root was `terraform/nodes/node-mini1`. The new root is
`infra/terraform/stacks/vn`. There is no configured remote backend. The
operator's local state at serial 46 holds six guest objects plus the Debian
template and three data sources. The provider is `bpg/proxmox` 0.70.1
(`~> 0.70.0`), with the original lockfile. The VN root does not query Canada.

| Plan mode | Before, relocation-only and final | Matching managed actions |
| --- | --- | --- |
| Refresh enabled | 0 add, 3 update, 1 destroy | 100 removes a blank DNS domain, 101 starts and removes a blank DNS domain, 104 starts, 105 destroys |
| `-refresh=false` | 0 add, 2 update, 1 destroy | Same actions except the 104 start is visible only after refresh |

The five relocated inputs initially matched byte-for-byte. The final
configuration derives the same placement node, guest names and VMIDs from canonical inventory. Managed
addresses, actions, before/after values, unknowns and replacement paths compared
equal within each plan mode. State and its backup matched their pre-change
copies after comparison. The plan files include private data and stay off Git.
See [discrepancies](../reference/configuration-drift.md) for the VMID 101 and 105 retirements and remaining VMID 106 and 108 gaps.

## Operator procedure after review

1. Freeze writers to the local state. In private storage, record its lineage,
   serial, checksum and `terraform state list`. Create a protected backup of
   the state and private inputs. Keep the existing operational directory as the
   rollback copy.
2. Plan against a private copy of that state specifically. To avoid unexpected
   auto-loaded variables, use a clean checkout of the new root and pass just the
   intended variable file. The plan command returns 2 when it finds changes.

   ```sh
   just plan vn /private/validation/terraform.tfstate /private/validation/operator.tfvars
   ```

3. Confirm all addresses and VMIDs match the legacy state and compare the
   managed-action set with a fresh legacy plan. A create, replacement, or delete
   without an approved disposition blocks cutover. For 106 and 108 decide
   lifecycle ownership before importing either. An import needs
   the matching reviewed declaration and a no-change plan against a copy first.
4. After separate authorization and a safe plan, choose exactly one writable
   local state path. Use a checked, byte-identical copy at the chosen new
   operator location. Keep the legacy copy read-only and switch operator paths
   together. A path-only move has no address migrations. If a subsequent change
   does write newer state, reconcile that lineage and serial before rollback.
   Pointing the old root at stale state risks recreating existing guests.

Keep module extraction, provider upgrades, a remote backend and Canada state
creation in separate changes. A later state-address change needs explicit
`moved` blocks or a separately approved state procedure and an address-level
plan comparison.

## HA placement risk

In 0.70.1, container `node_name` is a replacement field. Refresh calls the API
on the stored node and clears the state ID if that endpoint reports the container
absent. A native HA relocation can therefore look like a missing guest, and
editing the configured node can plan a replacement. Ignoring node changes does
not fix a node-scoped read. Before designating a Terraform-owned guest HA-managed,
rehearse migration, failover, refresh and failback with an expendable guest in
an isolated cluster, including a plan while the original node is unavailable.
Require zero create, replace or move-back actions before adopting a solution.
[Provider schema](https://github.com/bpg/terraform-provider-proxmox/blob/v0.70.1/proxmoxtf/resource/container/container.go#L798) · [Provider read](https://github.com/bpg/terraform-provider-proxmox/blob/v0.70.1/proxmoxtf/resource/container/container.go#L2098)
