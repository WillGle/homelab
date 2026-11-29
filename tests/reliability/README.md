# Reliability exercises

Each rehearsal needs an approved target and window, a validated recovery point,
measurement start/end timestamps and an abort/return procedure. Start with an
isolated restore and measure the recovered data timestamp and service recovery
time against the workload's RPO and RTO. See the [failure scenario
matrix](../../docs/src/concepts/reliability.md#failure-scenario-matrix) and
[recovery procedure](../../docs/src/how-to/recovery.md).

Schedule host failure, ingress failure, quorum loss, WAN partition, application
rollback and geographic recovery separately. For stateful tests, verify the
original writer is fenced before allowing the recovery writer. Keep the
fixture, result, infrastructure revision and incident timeline with the test
record. Use protected storage for operational logs.
