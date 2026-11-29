# Plank Platform

Infrastructure as code for a private platform on Proxmox VE in Vietnam and Canada. Start with the [operator index and architecture diagrams](docs/README.md).

- [Terraform](terraform/nodes/node-mini1/) declares the lifecycle of managed Proxmox guests.
- [Ansible](ansible/) configures hosts and applications.
- [Provisioning procedures](docs/operations/provisioning.md) cover preflight, change review and emergency reconciliation.
