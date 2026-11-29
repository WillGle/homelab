# Terraform scopes

[VN](stacks/vn/) contains the existing guest and template resources. Placement is
selected by the `terraform_vn_lxc_placement` group in the canonical inventory.
Managed guest names and VMIDs are selected by their existing resource labels.
The resource addresses and the provider lock have the same meanings as in the
previous directory. See the [migration procedure](../../docs/src/how-to/terraform-migration.md).

Canada is an independent Proxmox deployment scope. It currently has no approved
Terraform-managed resources or state. Its read-only operations use `site_ca`.
Create a Canada root and its independent state when it has a resource to adopt
or provision. Keep VN plan inputs independent of Canada reachability.

An independent Cloudflare edge root and state are permitted only after
the account audit and scoped review. Static validation limits managed
edge resources to the Free-only allowlist in the
[edge ADR](../../docs/src/decisions/ADR-008-edge-free-only.md).

Extract a shared LXC or VM module when there is a reusable lifecycle or policy.
Review address changes, moved blocks and provider upgrades as separate changes.
