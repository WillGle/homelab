# Summary

- [Home](overview.md)

# Getting started

- [Prerequisites and local checks](getting-started/setup.md)
- [Check a site](how-to/discovery.md)
- [Read the inventory](inventory/overview.md)

# Concepts

- [How the lab works](architecture.md)
- [Hosts and guests](concepts/compute.md)
- [Networking](concepts/networking.md)
- [Public access](concepts/services.md)
- [Storage](concepts/storage.md)
- [Backups](concepts/backup-and-dr.md)
- [Monitoring](concepts/observability.md)
- [Failure scenarios](concepts/reliability.md)
- [Infrastructure as code](concepts/management.md)

# How-to guides

- [Maintain the lab](operations.md)
- [Configure guests and replace hosts](how-to/provisioning.md)
- [Move Terraform state](how-to/terraform-migration.md)
- [Recover from an outage](how-to/recovery.md)
- [Secure the lab](security/remediation.md)
  - [Isolate networks](security/network-isolation.md)

# Reference

- [Architecture diagrams](concepts/platform.md)
- [Hardware and capacity](inventory/hardware.md)
  - [Guests](inventory/compute.md)
  - [Disks](inventory/storage.md)
  - [Network access](inventory/network.md)
  - [Ports and dependencies](inventory/services.md)
  - [Routes](inventory/releases.md)
- [December 2026 baseline](baseline.md)
- [Evidence and audits](reference/discovery-evidence.md)
  - [Archived operator captures](reference/archived-captures.md)
  - [Hardware](reference/hardware.md)
  - [Hypervisors](reference/hypervisors.md)
  - [Network](reference/network.md)
  - [Storage](reference/storage.md)
  - [Workloads](reference/workloads.md)
  - [Configuration drift](reference/configuration-drift.md)
  - [Gaps and unknowns](reference/gap-analysis.md)
  - [Repository audit](reference/repository-audit.md)
- [Design decisions](decisions/index.md)
  - [ADR-001 · Execution authority](decisions/ADR-001-management.md)
  - [ADR-002 · Compute and quorum](decisions/ADR-002-compute.md)
  - [ADR-003 · Storage](decisions/ADR-003-storage.md)
  - [ADR-004 · Network](decisions/ADR-004-network.md)
  - [ADR-005 · Ingress](decisions/ADR-005-ingress.md)
  - [ADR-006 · Data protection](decisions/ADR-006-protection.md)
  - [ADR-007 · Site-scoped state](decisions/ADR-007-site-state.md)
  - [ADR-008 · Cloudflare Free-only edge](decisions/ADR-008-edge-free-only.md)
  - [ADR-009 · Replaceable Proxmox hardware](decisions/ADR-009-hardware-replacement.md)
- [Roadmap](roadmap.md)
