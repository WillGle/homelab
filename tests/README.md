# Platform checks

- `just test` runs [offline checks](static/check.sh) in local development and PR CI.
  Dependency downloads can need internet access. Checks use no host credentials.
- `just test-live vn /absolute/path/to/connections.yml` checks [live access](integration/README.md).
  Use `ca` independently for Canada.
- [Reliability exercises](reliability/README.md) require separate authorization and
  a scheduled rehearsal. They have no normal CI entrypoint.
