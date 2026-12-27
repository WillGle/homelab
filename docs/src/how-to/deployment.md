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

The operator checked GitHub on 23 December 2026.

| Repository or branch | Verified behavior |
|---|---|
| OpenBranch main | Only `ci.yml` is present. Foundation runs fast, integration, browser and redeploy tests on GitHub-hosted Ubuntu for pushes to main and pull requests. It uploads test artifacts. It has no registry push or production deployment step. |
| OpenBranch test branch | A manual branch sync from Forgejo passed the GitHub mirror test on 11 December. |
| Homelab main | Platform static checks passed on 30 November. The expanded staging workflow is local. |

The five most recent OpenBranch main runs failed. The [8 December run](https://github.com/WillGle/open-branch/actions/runs/48039560386)
failed at `pnpm test:run integration`. Resolve the failure before promoting
any release. The local OpenBranch checkout contains untracked release
and deploy workflows for GHCR and a self-hosted runner. These files do
not establish a running deployment pipeline.

An isolated replay of the failed commit reproduced four database test
failures. The migration needed two application roles. Two tests also
assumed the database administrator was named postgres. A local test fix
created non-login roles in the disposable database and used the actual
administrator name. All 476 integration tests passed on Node 24 with
PostgreSQL 16. A second local run used Node 22.22.2, the version in the GitHub workflow.
All 100 fast tests, 476 integration tests and 130 browser tests passed.
The Docker redeploy test passed with 20 simulated users after restoring
the normal Git file permissions in the build context. The fix remains
local. Verify the patched commit on GitHub before promoting it.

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
