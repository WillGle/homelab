# Plank Platform

Infrastructure repository for a private homelab running on three Proxmox nodes across Vietnam and Canada. Start with the [architecture index](docs/README.md) for diagrams and quick checks.

## Three-node layout

```mermaid
flowchart LR
    Internet["Internet"] --> Edge["Cloudflare Tunnel"]
    Edge --> Mini["pve-mini · Vietnam<br/>Gateway and primary workloads"]
    Mini -->|"Verified recovery point"| Ryzen["pve-hp-ryzen · Vietnam<br/>Local backup and recovery"]
    Ryzen -.->|"Planned off-site backup"| Lenovo["pve-lenovo-m920q · Canada<br/>Site recovery and external monitoring"]
```

| Node | Verified baseline | Planned role |
|---|---|---|
| `pve-mini` | Public gateway, primary workloads and staging. Production data uses internal SSD storage. | Primary node in the Vietnam HA pair. |
| `pve-hp-ryzen` | Holds a tested recovery point and a stopped restore guest. | Local failover, scheduled backup, staging and the deploy runner after the RAM upgrade. |
| `pve-lenovo-m920q` | Standalone Proxmox host in Canada. | Off-site backup, external monitoring and manual site recovery. |

The Vietnam nodes share a LAN. Local HA and off-site replication are planned. See the [platform architecture](docs/platform-architecture.md) for quorum and recovery boundaries.

## Repository layout

| Path | Responsibility |
|---|---|
| [`docs/`](docs/README.md) | Platform architecture, workload placement, networking, storage, recovery, deployment, observability and security. |
| [`terraform/nodes/node-mini1/`](terraform/nodes/node-mini1/) | Proxmox guest definitions for Mini and an example variable file. |
| [`ansible/`](ansible/) | Host inventory, baseline configuration and Docker setup. |
| [`roadmap.md`](roadmap.md) | Platform milestones, dependencies and acceptance checks. |

## Review an infrastructure change

Use [Terraform](terraform/nodes/node-mini1/) for guest lifecycle and [Ansible](ansible/) for host configuration. Check the live inventory and Terraform state before planning a change to existing guests.

```bash
cd terraform/nodes/node-mini1
cp -n terraform.tfvars.example terraform.tfvars
# Set the Proxmox endpoint, API token and SSH public key in terraform.tfvars.
terraform init
terraform plan
```

Review every proposed create, update and destroy before applying the plan. For deployment scope, network access and restore requirements, see [deployment](docs/deployment-architecture.md), [security](docs/security-architecture.md) and [backup and recovery](docs/backup-and-recovery-architecture.md).
