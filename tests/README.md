# Platform checks

- `just test` runs [offline checks](static/check.sh) in local development and PR CI.
  Dependency downloads can need internet access. Checks use no host credentials.
- `just test-live vn /absolute/path/to/connections.yml` checks [live access](integration/README.md).
  Use `ca` independently for Canada.
- [Reliability exercises](reliability/README.md) require separate authorization and
  a scheduled rehearsal. They have no normal CI entrypoint.

## GitHub Actions

| Check | Trigger | What to investigate first |
|---|---|---|
| Platform static checks | Every PR, main push and manual run | Workflow syntax, tool setup, then the failing command in `just test` |
| Kepler rollout smoke tests | Rollout input changes on PRs and main, or manual runs | The named step for targets, rollback, backups, logs or identity |
| Publish Kepler documentation | Book or publication changes on `docs` | Build checks, then the source commit recorded on `docs-site` |

For a manual rerun, select the same branch and verify the commit SHA.
Retry a network failure after checking the installer logs. Reproduce a
failing assertion before changing the code or test. A passing smoke run
covers disposable data only. Live site checks are separate.
