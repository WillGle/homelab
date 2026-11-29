# Management architecture

**Purpose and scope.** Owns management interface, execution authority and trust boundaries. The operating model is **ACCEPTED** as user policy. Runtime coverage is partial. See [management ADR](../decisions/ADR-001-management.md), [provisioning](../operations/provisioning.md) and [drift](../planning/configuration-drift.md).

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
    API --> M
    API --> R
    API --> L
    A -.->|"Extend configuration coverage"| R
    A -.->|"Extend configuration coverage"| L
    UI -.->|"Record emergency changes in IaC"| G
```

Proxmox VE is the virtualization foundation. Proxmox Web UI is the primary management and inspection interface. Terraform owns declarative provisioning and resource lifecycle. Ansible owns host and application configuration, deployment and operational automation. Git is authoritative for desired state. Use scoped private credentials for automation and distinct staging, production and backup permissions. Record emergency changes with evidence and reconcile through reviewed IaC. Evaluate additional management tooling only against a documented operational need.
