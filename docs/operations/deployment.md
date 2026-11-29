# Deployment procedure

**Purpose and scope.** Owns review, staging promotion, validation and rollback steps for application and configuration changes. **PROPOSED** release workflow. Check [current service path](../architecture/services.md), [backup requirements](../architecture/backup-and-dr.md) and [architecture decision on ingress](../decisions/ADR-005-ingress.md).

1. Name the change, workload, expected image digest or configuration revision and affected data. For first-party applications, run tests, build and scan in hosted CI. For upstream applications, validate the pinned image and config. Scope ingress changes and infrastructure plans independently.
2. Deploy the exact artifact to staging through an approved private runner where available. Keep build/PR execution off the private deploy runner. Use separate credentials and fixture or anonymized data. Verify comparable health, dependency behavior and schema/migration compatibility.
3. Review the artifact and smoke checks. Confirm production backup age and validated recovery path before schema or persistent-data changes. Approve the exact digest/change and document the rollback point.
4. Execute the reviewed production change through the declared mechanism. Exercise external HTTPS and expected application behavior, check worker and database status and record the revision and observed interruption.
5. If checks fail, isolate harmful writers, roll back to a known digest/config if compatible, and use the [recovery procedure](recovery.md) for data rollback. Preserve post-change writes before selecting a recovery point. Track outage duration and reconcile access or configuration changes in Git.
