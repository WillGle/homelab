# Deployment procedure

**Purpose and scope.** Owns review, staging promotion, validation and rollback steps for application and configuration changes. **PROPOSED** release workflow. Check [current service path](../concepts/services.md), [backup requirements](../concepts/backup-and-dr.md) and [architecture decision on ingress](../decisions/ADR-005-ingress.md).

1. Name the workload, expected image digest or configuration revision, and affected data. Run tests, builds and scans on GitHub-hosted runners for first-party applications. For upstream applications, validate the pinned image and config. Scope ingress changes and infrastructure plans independently.
2. Deploy the exact artifact or configuration revision to staging on `pve-hp-ryzen` through the approved deployment mechanism. Use separate credentials, endpoints and fixture or anonymized data. For infrastructure changes, exercise the equivalent configuration against isolated staging targets and review the environment-specific production plan separately.
3. Verify service health, critical user flows, dependency behavior, and applicable schema migration and rollback. Record the digest or revision and the staging results. A failing or missing check blocks production promotion. Verify the production backup and recovery point before schema or persistent-data changes.
4. Require a production approval from an administrator account before the deploy job runs. Configure the production environment to enforce this rule. Deploy the approved revision, then check external HTTPS, key user flows, the worker and the database. Record the revision and any downtime.
5. If checks fail, isolate harmful writers, roll back to a known digest/config if compatible, and use the [recovery procedure](recovery.md) for data rollback. Preserve post-change writes before selecting a recovery point. Track outage duration and reconcile access or configuration changes in Git.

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
