# Deployment architecture

## Quick check

Use GitHub Actions for common CI and keep release decisions at the workload level. The target is automated staging with a reviewed production step. Deployments and infrastructure changes are independently scoped.

```mermaid
flowchart LR
    PR["Pull request and review"] --> CI["GitHub-hosted CI"]
    CI --> Build["Applications<br/>Test, build and scan"]
    Build --> Registry["GHCR · immutable image digest"]
    Registry --> Stage["Private staging<br/>Deploy runner"]
    CI --> Image["Upstream images<br/>Validate pinned version"]
    CI --> Plan["Infrastructure<br/>Validate and review plan"]
    Stage --> Approve["Review exact change or digest"]
    Image --> Approve
    Plan --> Approve
    Approve --> Target["Deploy one workload or change"]
    Target --> Verify["Smoke test and recovery check"]
```

| Change type | Build or validation | Deployment |
|---|---|---|
| First-party applications | CI tests code and builds one image per component. | Promote the same digest from staging after review. |
| Upstream applications | Validate configuration and scan the pinned image. | Upgrade independently after verifying the backup and rollback path. |
| Shared infrastructure | Review Terraform plans and validate Ansible or ingress configuration. | Apply only to the approved scope. Test affected routes and recovery. |

## Access and state

Keep build and PR jobs on GitHub-hosted runners. Use a dedicated self-hosted runner for private staging deployments. Retain an operator-controlled production step until the release review and credential boundary can be enforced. Keep deployment credentials separate by environment. Import or reconcile existing infrastructure state before an automated apply. [Security](security-architecture.md) · [Placement](node-and-workload-placement.md)
