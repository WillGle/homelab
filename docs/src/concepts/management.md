# Management architecture

**Purpose and scope.** Owns management interface, execution authority and trust boundaries. The operating model is **ACCEPTED** as user policy. Runtime coverage is partial. See [management ADR](../decisions/ADR-001-management.md), [provisioning](../how-to/provisioning.md) and [drift](../reference/configuration-drift.md).

## Management and automation flow

**Current mechanisms and target coverage.** Solid paths describe established tooling and current scope. Dashed paths depict desired coverage and emergency reconciliation.

```mermaid
flowchart LR
    O["Operator"]
    G["Git · desired configuration"]
    T["Terraform · resource lifecycle"]
    A["Ansible · configuration and orchestration"]
    UI["Proxmox Web UI · visibility and operations"]
    API["Proxmox API"]
    subgraph VN["Vietnam"]
        M["Mini · managed guests and template"]
        R["Ryzen · PVE host"]
        S["Guest services"]
    end
    subgraph CA["Canada"]
        L["Lenovo · PVE host"]
    end
    O --> UI --> API
    G --> T --> API
    G --> A --> S
    A -->|"Verified capture"| B["Private operator backup receiver"]
    API --> M
    API --> R
    API --> L
    A -.->|"Extend configuration coverage"| R
    A -.->|"Extend configuration coverage"| L
    UI -.->|"Record emergency changes in IaC"| G
```

Proxmox VE is the virtualization foundation. Proxmox Web UI is the primary management and inspection interface. Terraform owns declarative provisioning and resource lifecycle. Ansible owns host and application configuration, deployment and operational automation. Git is authoritative for desired state. Use scoped private credentials for automation and distinct staging, production and backup permissions. Record emergency changes with evidence and reconcile through reviewed IaC. Evaluate additional management tooling only against a documented operational need.

## Repository execution boundaries

```mermaid
flowchart LR
    Git["Git checkout"] --> Just["just · explicit workflows"]
    Git --> CI["GitHub Actions · offline checks"]
    Infra["infra · inventory and lifecycle"] --> T["Terraform VN root"]
    Infra --> A["Ansible · per-site discovery and guest configuration"]
    Apps["apps · workload requirements"] -.->|"Reviewed deploy specifications"| A
    Just --> T
    Just --> A
    Just --> Docs["docs · mdBook"]
    Just --> Tests["tests · verification"]
    CI --> Tests
    Ops["Operator's private connection and state inputs"] --> T
    Ops --> A
```

Solid arrows show implemented repository interfaces. Dashed arrows mark
future Ansible application deployment coverage.

| Resource or field | Current authority | Automation boundary |
| --- | --- | --- |
| Stable names, sites, role groups and guest identity | [Canonical inventory](https://github.com/WillGle/homelab/blob/main/infra/inventory/hosts.yml) | Ansible consumes groups directly. Terraform derives its current VN placement host plus managed guest names and VMIDs. Physical cluster membership is observed separately |
| Declared guest lifecycle, vCPU, RAM, disk and NIC configuration, template | VN Terraform root and serial 50 operator-owned local state | 106 and 108 remain operator-owned. Isolated imports triggered replacements and failed validation |
| Guest OS packages, timezone and Docker service | Ansible baseline and Docker playbooks for their respective groups | Terraform defines virtual hardware, initial networking and boot intent |
| Proxmox configuration, networking, firewall, HA, replication | Proxmox and operator; observed configuration | Native runtime automation is conditional on reviewed configuration ownership and validation |
| Tailscale, Cloudflare DNS/tunnels, Caddy and monitoring | Existing platform services and operator configuration | Capture and review current definitions before adding scoped Ansible management |
| OpenBranch and other workload releases | Application and operator release workflows | App source and builds stay external. Plank owns approved runtime placement and infrastructure integration |
| Data retention, application backups and restore | Ansible capture and verification commands. Operator owns execution and retention | Scheduled capture and geographic transfer require approval. Guest archives and application backups are separate inputs |
| Credentials, SSH endpoints and raw observations | Private operator stores | Keep secrets, state, DHCP observations and sensitive captures outside canonical inventory and document only sanitized evidence |
