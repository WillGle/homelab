# Deployment procedure

The product repository builds and tests the application. Kepler checks
where it can run, how traffic reaches it and how to recover it.

## Register an application

1. In `infra/inventory/catalog.yml`, check the host, guest ID, disk and
   capacity. Set the guest's `app_environment` to `staging` or `production`.
   A guest without this field cannot be targeted by an application manifest.
2. Add `apps/<name>/app.yml` and `compose.yml`. See the
   [Draw example](https://github.com/WillGle/homelab/tree/main/apps/excalidraw).
   Pin the image digest. Declare the owner, guest limits, mounts, routes,
   secret references, health endpoint and recovery instructions.
3. Run `just inventory-build` and `just inventory-check`. Review the
   [generated routes](../docs/src/inventory/releases.md) and commit them with the manifest.

The inventory checks guest limits. Set and verify container limits separately
when services share a guest. The current format supports one environment
per application directory. Registration does not deploy a service.

Review [traffic routing](../docs/src/concepts/services.md), [backup requirements](../docs/src/concepts/backup-and-dr.md)
and the [ingress decision](../docs/src/decisions/ADR-005-ingress.md).

## 1. Identify the release

Record the workload, image digest or configuration revision, and affected data.

- For your own apps, run tests, builds and scans on GitHub-hosted runners.
- For upstream apps, validate the pinned image and configuration.
- Review ingress and infrastructure changes separately.

## 2. Stage the exact revision

Use the approved deployment method on `pve-hp-ryzen`. Keep credentials and
endpoints separate from production. Use fixtures or anonymized data.

Test infrastructure changes in isolation. Review the production plan separately.

## 3. Decide whether to proceed

Check service health, key user journeys, dependencies and any schema migration
and rollback. Record the tested revision and results.

**Stop if a check fails or is missing.** Verify the production backup and
recovery point before changing the schema or stored data.

## 4. Deploy with approval

Configure the production environment to require administrator approval before
the job runs. Deploy the approved revision. Check external HTTPS, key user
journeys, the worker and the database. Record the revision and downtime.

## 5. Roll back a failed release

Isolate any process making harmful writes. Roll back to a known image or
configuration if compatible. Preserve new writes before choosing a recovery
point. Follow the [recovery procedure](../docs/src/how-to/recovery.md) for data rollback.

Record outage duration and reconcile access or configuration changes in Git.

## Current workflows

| Workflow | When it runs | What a pass means |
|---|---|---|
| [Platform static checks](https://github.com/WillGle/homelab/actions/workflows/static.yml) | Every pull request and push to `main` | `just test` validated the repository, including infrastructure, inventory, unit tests, secrets and the book. |
| [Kepler rollout smoke tests](https://github.com/WillGle/homelab/actions/workflows/staging.yml) | Changes to rollout inputs on a pull request or push to `main`, or a manual run | The hosted runner tested Compose, alerts, rollback, backups and supporting services with disposable data. No guests were changed. |
| [Publish Kepler documentation](https://github.com/WillGle/homelab/actions/workflows/docs.yml) | Book, publication workflow or book checker changes pushed to `docs` | The verified book reached `docs-site`. The gateway fetches that branch separately. |

**If the website looks old**, compare the source commit recorded on
`docs-site` with the tip of `docs`. A successful check on `main` builds a
preview without publishing it. When updating the separate publication
branch, include the book assets and matching diagram checker. Review
branch-specific content before publishing.

### What to verify on the host

- **Isolation** — Confirm the guest identity, private access and separate
  credentials. Keep test data away from production volumes.
- **Capacity** — Check available CPU, memory, disk space and restore space
  under load. Verify that existing services remain responsive.
- **Health** — Test both the local endpoint and the intended route.
  Confirm a failed probe reaches the operator.
- **Recovery** — For persistent data, record backup age, restore a sample
  in isolation and measure recovery time. For a stateless service,
  demonstrate a rebuild from the pinned image and configuration.

Record the result, revision and remaining risks for each service. The
[service catalog](../docs/src/inventory/services.md) includes older workloads that
do not yet have a release manifest.

## Release lifecycle

Finish the hosted CI/CD path and verify staging on Ryzen before the
first promotion to Mini. Use the same image digest or configuration
revision that passed staging. See the [application boundary](https://github.com/WillGle/homelab/blob/main/apps/README.md)
and the [observed workload map](../docs/src/reference/workloads.md) for current placement.

```mermaid
flowchart LR
    CI["GitHub Actions · tests and immutable artifact"] -.-> ST["Ryzen · staging"]
    ST -.-> Check{"Staging checks pass?"}
    Check -.->|no| Fix["Fix and rerun staging"]
    Check -.->|yes| Review["Administrator approval and backup check"]
    Review -.-> Deploy["Mini · promote same digest or revision"]
    Deploy -.-> Smoke{"Public and dependency checks pass?"}
    Smoke -.->|yes| Record["Record revision and evidence"]
    Smoke -.->|no| Rollback["Rollback image or invoke recovery"]
```

The dashed arrows show the proposed promotion process. The generic
Compose rehearsal targets a disposable local test or Ryzen VM 110.
Verify the target and the approved deployment procedure for each service.
