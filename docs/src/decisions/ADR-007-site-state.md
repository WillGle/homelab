# ADR-007 · Site-scoped Terraform state

**Status** — Accepted for repository layout. Current state cutover and creation
of a Canada Terraform state are deferred.

## Why separate the sites?

Vietnam's existing objects share one local state and current provisioning
endpoint. Canada operates independently and the observed WAN is subject to
high-latency DERP routing. Geographic site membership is separate from Proxmox
cluster and quorum membership.

## State layout

Keep the Vietnam resources in one root to retain their addresses and
dependencies. Create an independent Canada root and state for an approved
Canada lifecycle. A single cross-site state couples recovery operations to
unrelated site access. State per host adds ownership and migration work as
native placement evolves. The current layout keeps local recovery scope
together with the option to choose a backend separately.

## When to review this choice

Reconsider on the first approved Canadian resource, when more than one
operator needs coordinated state locking, or when a provider can safely
track native HA-relocated guests. See [the plan and provider evidence](../how-to/terraform-migration.md).
