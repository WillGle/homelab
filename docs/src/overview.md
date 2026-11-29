# Plank Platform

The [platform diagrams](concepts/platform.md) show physical, current and target
architecture. Proxmox Web UI provides infrastructure visibility and operations.
Terraform provisions declared guests and Ansible configures guests and gathers
host evidence. [Ownership and automation](concepts/management.md) describes
this division of work.

Vietnam hosts production and local recovery infrastructure. Canada is independently
operated and is a candidate for off-site protection and disaster recovery.
The specialized Vietnam worker is on demand and outside production availability
dependencies. See the [observed inventory](reference/discovery-evidence.md)
and the [roadmap](roadmap.md) for the boundary between evidence and plans.

- [First local checks](getting-started/setup.md)
- [Discover a site](how-to/discovery.md)
- [Reconcile Terraform state and configuration](how-to/terraform-migration.md)
- [Release or recover an application](how-to/deployment.md)
- [Architecture decisions](decisions/README.md)
