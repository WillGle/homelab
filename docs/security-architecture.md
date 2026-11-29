# Security architecture

## Quick check

The public edge exposes selected HTTPS routes. Application listeners, infrastructure management, staging and backup stay on private paths. CI, deployment and backup use separate permissions.

```mermaid
flowchart LR
    Internet["Internet"] --> Edge["Public HTTPS edge"]
    Edge --> Ingress["Private gateway"]
    Ingress --> App["Private application listener"]
    Admin["Operator"] --> VPN["Private management network"]
    VPN --> Hosts["Proxmox and guest management"]
    CI["GitHub-hosted CI"] --> Registry["Image registry"]
    Registry --> Staging["Restricted staging deploy"]
    Operator["Reviewed production deploy"] --> App
    App --> Backup["Separate backup destination"]
```

| Boundary | Design |
|---|---|
| Public vs. private | Route selected public hostnames through the gateway. Use private access for node and guest management. |
| Staging vs. production | Separate application state and credentials. Use fixture or anonymized data for routine staging. |
| Build vs. deploy | Build and scan on hosted CI. Scope a private deploy runner to approved staging work. Keep production approval distinct. |
| Deploy vs. backup | Separate access to create, read and delete backups. Verify which data may be copied off-site. |

Scan code and secrets at PR time. Scan the exact image digest before deployment and periodically rescan deployed digests as new CVEs are published. Start with tools that run inside CI. Add an on-premises registry or a central code-quality server when multiple workloads need those services. [Deployment](deployment-architecture.md) · [Network](network-and-ingress.md)
