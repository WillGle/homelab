# Relocate the VN Terraform root

**Production cutover requires approval.** See the [December plan review](../reference/configuration-drift.md#december-plan-review) for the later DNS fix.

The configuration
relocation and serial 50 plan comparison are **VERIFIED** on 2026-11-29.
The legacy directory still holds the authoritative local state and private
variables. No backend or provider change has been made.

## Current production baseline

The authoritative checkout-relative state is
`terraform/nodes/node-mini1/terraform.tfstate`. Its serial is 50 and it holds
five managed addresses (four guest containers and the Debian template) plus
three data addresses. The operator has an owner-only checksum-verified copy of
this state, its predecessor and its private variable file. The plan copies
and authoritative state compared byte-identical after the read-only plans.

| Serial 50 plan | Add / update / destroy | Managed changes |
| --- | --- | --- |
| Relocated root, refresh off | 0 / 1 / 0 | 100 normalizes the blank DNS domain |
| Relocated root, refresh on | 0 / 2 / 0 | Same 100 change, and 104 would start |
| Historical root, current retirements applied to the comparison config | Identical in both modes | All managed addresses and planned values matched |

The unadjusted historical root proposed creating the retired 101. Retain it
only as historical reference. Neither gateway normalization nor starting 104
is required for moving a local state file.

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

1. After approval, stop operator and CI state writers for the cutover. In
   private storage, record lineage, serial, checksum and `terraform state list`
   again. If any evidence changed, repeat the comparison. Store the rollback
   copy and private inputs with directory mode 0700 and file mode 0600.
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
4. Stage the byte-identical state and variables in
   `${XDG_STATE_HOME:-$HOME/.local/state}/plank/terraform/vn`. Check the
   checksum, lineage and addresses there. Move the legacy writable state to its
   protected rollback location and make it read-only before making the new
   location writable. Point the operator at the new directory and repeat the
   refreshed plan. The impact is limited to which file Terraform uses.
5. Before any new state write, rollback by disabling the destination state
   and restoring the verified legacy copy and operator path. After a new state
   write, reconcile the newest lineage and serial before moving state again.
   The old HCL is unsuitable for apply because it describes a retired guest.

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

Source inspection of v0.124.0 found cluster-wide LXC node discovery before the
node-scoped config read, a container `migrate` option, and refresh handling for
`unprivileged`, features and boot policy. It still depends on the configured
provider endpoint and cluster visibility. An intentional `node_name` mismatch
can still reconcile placement. No production provider setting was changed.
Test refresh and plan after migration, when the original node is unavailable,
and after failback using an expendable cluster before approving an upgrade.
[v0.124.0 container implementation](https://github.com/bpg/terraform-provider-proxmox/blob/v0.124.0/proxmoxtf/resource/container/container.go)

## OpenBranch adoption rehearsal

### Original provider

**FAILED_VALIDATION** with bpg/proxmox 0.70.1. Both IDs imported into a cloned
serial 50 state with `pve-mini/106` and `pve-mini/108`. The refreshed plan
proposed replacement for both. In addition to the two pre-existing changes, it
showed 2 adds and 2 destroys.

| Imported field | Rehearsal result |
| --- | --- |
| `unprivileged` | Import left null where both API records show true. Choosing the observed value triggers replacement |
| `operating_system` | Import returned Debian with an empty original template ID. Removing the block triggers replacement, and the schema requires a valid template ID when the block is supplied |
| `features`, `start_on_boot` | Import left empty/null where Proxmox reports nesting and keyctl, with boot disabled for 106 and enabled for 108 |
| `console`, `initialization`, `network_interface` | Imported console defaults, empty DHCP gateway and assigned MAC need representation if the provider also plans a change after the replacement causes are resolved |

### Candidate provider

**VERIFIED · bpg/proxmox 0.124.0 copied-state rehearsal, 2026-11-29
16:00 UTC.** The provider populated unprivileged mode, boot policy and
features from Proxmox. With the original fixture it still planned to
replace both guests because the imported Debian OS block has an empty
original template ID. The
[inactive candidate](https://github.com/WillGle/homelab/blob/main/infra/terraform/stacks/vn/openbranch.tf.example)
now declares the observed two-console-TTY setting, imports canonical
`node/VMID` pairs, and requires the resulting resource IDs to match the
canonical VMIDs. It prevents destruction and leaves the OS block and
deprecated provider-only `timeout_start` outside reconciliation. The
provider preview reported Debian for both guests. Recreating either guest
from an image or backup requires its separately reviewed recovery procedure.

| Rehearsal | Result |
| --- | --- |
| Copied serial 50, pinned provider without adoption fixture | 0 adds, 2 updates, 0 destroys. 100 normalizes its DNS domain and 104 would start |
| Full declarative import preview on a pristine copy | 2 imports, 0 adds, 2 updates, 0 destroys. Managed changes to existing objects matched the comparison plan |
| Import preview targeted to 106 and 108 | 2 imports, 0 adds, 0 changes, 0 destroys |
| Full follow-up using the separately imported state copy | 106 and 108 both `no-op`. The two pre-existing updates were unchanged |

Both guests retained their identity, running state, NIC and mount values.
The targeted plan rendered as text with the pristine legacy state. JSON
rendering also passed after removing only the cached, deprecated datastore
data-source object from a separate scratch copy. That cached object still
held an `active` field incompatible with the candidate schema. The
operational state remained byte-identical to the protected serial 50 copy.

### Repeat the rehearsal

To repeat, copy the VN root, inventory, state and private inputs to protected
scratch storage. Set the scratch provider constraint to `= 0.124.0` and
initialize a separate lockfile. Save a refreshed baseline plan before
loading `openbranch.tf.example` as `openbranch.tf`. Save a new full plan and
compare the managed actions and before/after values from `terraform show
-json`. Check each import ID, require both guest actions to be `no-op`, and
confirm the baseline changes match. Keep saved plans and private inputs out
of Git.

### Production ownership

**BLOCKED_APPROVAL · production ownership.** Review a provider transition
before switching the VN provider. Once the operational root is approved
for the candidate, back up its active state, refresh the comparisons and
approve an import-only state operation for `pve-mini/106` and
`pve-mini/108`. Require those two imports and zero infrastructure actions.
The full plan includes separate 100 and 104 updates which are outside this
operation. After an import, verify both state addresses and no-change guest
actions. Roll back a state-only import by restoring the protected input
state with all state writers paused and no subsequent state writes.

[Provider schema](https://github.com/bpg/terraform-provider-proxmox/blob/v0.70.1/proxmoxtf/resource/container/container.go#L798) · [Provider read](https://github.com/bpg/terraform-provider-proxmox/blob/v0.70.1/proxmoxtf/resource/container/container.go#L2098)

## Hardware replacement reconciliation

Capture native guest identity and actual node/storage after the approved
migration or restoration. Update the intended placement on a root copy
and point the provider to a surviving, verified same-site endpoint.
Preserve the address and expected VMID. Keep VN, CA and Cloudflare edge
state and credentials separate. The edge root remains gated by the account
audit.

For each resource, choose refresh if the native object is still visible
under the current binding. Use declarative import for an unmanaged
object or native restore followed by adoption. For an existing binding
with changed identity, use a separately reviewed state procedure on a
copy. For a missing, unrecoverable object, authorize a separate recreation
plan after checking its data and dependencies. Retain the original state
and lineage checksum. Pause state writers before any approved state change.
Do not refresh stale state against a reconstructed API until each
binding has been reviewed.

Create a full saved plan on that copy and render it with
`terraform show -json`. Keep both files private. Run
`just check-reconciliation /private/plan.json`, adding
`--import 'ADDRESS=NODE/VMID'` once per expected declarative import.
This check rejects any managed action and unexpected imports or moves.
The two existing VN changes documented above therefore block a full clean
plan. No plan can show that an omitted guest is safe, so independently
compare addresses, IDs, node/storage visibility and provider versions
against the protected state and native inventory. Review a state-only
plan explicitly and require a clean post-reconciliation plan and
operational acceptance before retiring the old machine.
