# Deployment procedure

**Proposed release process.** Check the [current workflows](#current-workflows)
before starting. The December review found failing tests on OpenBranch main
and no automated production deployment.

Review [traffic routing](../concepts/services.md), [backup requirements](../concepts/backup-and-dr.md)
and the [ingress decision](../decisions/ADR-005-ingress.md).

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
point. Follow the [recovery procedure](recovery.md) for data rollback.

Record outage duration and reconcile access or configuration changes in Git.

## Current workflows

### Kepler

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

### OpenBranch

[OpenBranch](https://github.com/WillGle/open-branch/actions) owns application
releases. The proposed hosted jobs use Tailscale SSH to reach a single deployment target.
Kepler's smoke tests run only on the GitHub runner.

| Workflow | Purpose |
|---|---|
| CI | Run fast checks, integration tests, browser tests and a disposable redeploy on pull requests, main pushes and manual runs. |
| Release | Build and publish web and worker images to GHCR after successful main push CI. Version tags and manual releases also require both main push CI jobs to pass on the exact commit. |
| Deploy staging | Deploy a release to Ryzen. Automatic deployment requires a successful main release and `STAGING_DEPLOY_ENABLED=true`. |
| Deploy production | Manually promote a main commit with a successful staging status and explicit confirmation. |
| Cleanup images | Prune older GHCR versions weekly. Manual runs default to a dry run. |

### Last verified blockers

The [26 December CI run](https://github.com/WillGle/open-branch/actions/runs/51893906427)
passed fast checks but failed four database integration tests. The lifecycle
tests lacked application roles. The role tests assumed a `postgres` account
while CI used `foundation`. Release and staging were skipped.

On 28 December, all 477 integration tests passed locally with fresh PostgreSQL 16 containers.
The [hosted rerun](https://github.com/WillGle/open-branch/actions/runs/52216675433)
also passed browser and disposable redeployment checks after the UI selectors were updated.

An earlier local rehearsal created the missing roles and used the actual
administrator name. On Node 22.22.2, 100 fast tests, 476 integration tests
and 130 browser tests passed. The redeploy drill passed with 20 simulated
users. Verify the fix on the remote commit before promotion.

The old deployment jobs expected a self-hosted runner labelled `deploy`.
The December review found no registered runner or staging enable flag.

### Hosted deployment setup

The proposed OpenBranch workflow
uses GitHub-hosted jobs with short-lived Tailscale identities. Before enabling deployment,

1. Bind each identity to the trusted OpenBranch workflow on main.
2. Restrict staging to Ryzen CT 106 and production to Mini CT 108.
3. Configure the matching Tailscale client ID, audience and target host in GitHub.
4. Verify the restricted deploy command and rehearse rollback on Ryzen.

Production still requires manual confirmation and a successful staging
status for the same commit.

The 11 December Forgejo mirror test ran on a separate branch. It only
verified branch synchronization.

### Registry evidence

Zot on VM 110 passed a staging push and pull test. On 23 December 2026,
its only tagged image matched none of the live OpenBranch images
(web, worker or database). Production web and
worker containers use local image tags. The upstream registry for those
images is unconfirmed. Match immutable digests before attributing a release
to a registry.

## Release lifecycle

Finish the hosted CI/CD path and verify staging on Ryzen before the
first promotion to Mini. Use the same image digest or configuration
revision that passed staging. See the [application boundary](https://github.com/WillGle/homelab/blob/main/apps/openbranch/README.md)
and the [observed workload map](../reference/workloads.md) for current placement.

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

Dashed arrows denote the proposed promotion workflow. The local OpenBranch
checkout's release documentation predates the observed production placement.
Verify live artifact and release controls through their owner before using a
production release command.
