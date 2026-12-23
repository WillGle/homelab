# Terraform scopes

[VN](stacks/vn/) contains the existing guest and template resources. Placement is
selected by the `terraform_vn_lxc_placement` group in the canonical inventory.
Managed guest names and VMIDs are selected by their existing resource labels.
The resource addresses and the provider lock have the same meanings as in the
previous directory. See the [migration procedure](../../docs/src/how-to/terraform-migration.md).

VN requires TLS verification. Use the DNS name on the Mini certificate.
Obtain the Mini CA through an SSH connection with a verified host key.
Set `SSL_CERT_FILE` to its absolute path for direct Terraform commands.
The plan wrapper uses `plank-private/rollout/mini-ca.pem` when present
unless you set `SSL_CERT_FILE`. Keep `proxmox_insecure` false.

[Canada](stacks/ca/) plans VMID 100 for independent monitoring and its pinned
Debian template. Bootstrap requires an approved create-only plan, a dedicated
Lenovo Proxmox API token via `PROXMOX_VE_API_TOKEN`, and TLS trust for the
Lenovo endpoint. Keep the endpoint in a private `.tfvars` file and the local
backend and saved plan in a protected directory outside the checkout.

```sh
just plan ca /private/ca.tfstate /private/ca.tfvars /private/ca-monitoring.tfplan
```

On a fresh deployment, the state path can be absent. The plan must create
only the Lenovo template and monitoring guest. After applying the separately
approved saved plan, use `just configure-ca-monitoring /private/connections.ini`.
Recheck the guest and the VN monitoring service. A rollback plan can remove
the two new resources after reviewing any collector data worth retaining.

An independent Cloudflare edge root and state are permitted only after
the account audit and scoped review. Static validation limits managed
edge resources to the Free-only allowlist in the
[edge ADR](../../docs/src/decisions/ADR-008-edge-free-only.md).

Extract a shared LXC or VM module when there is a reusable lifecycle or policy.
Review address changes, moved blocks and provider upgrades as separate changes.
