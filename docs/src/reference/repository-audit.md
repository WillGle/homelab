# Repository refactor audit

## Reference reviewed

The audit used the reference checkout at
[`7485d82`](https://github.com/khuedoan/homelab/tree/7485d8201f65e852046bc68c7790957d7da59113).
Its root separates infrastructure, applications, documentation and tests.
`justfile` delegates work to the responsible domain. The infrastructure
entrypoint selects environment-scoped state, provisions dependencies, then
reconciles secrets, identity and Git services. Staging and production share
infrastructure modules, composing real input files with separate state.
Application manifests track workload settings and image versions. The mdBook
has learning, concept, task and reference sections. Static checks and
explicitly targeted live suites share operator entrypoints. A locked tool
environment and Renovate reduce dependency drift.

## What Kepler adopted

Kepler separates infrastructure, applications, documentation and tests.
Each command targets an explicit scope. Local checks and live tests run separately.
The stack remains Proxmox, Terraform, Ansible, Tailscale, Cloudflare Tunnel and
existing release mechanisms. Scope selection is explicit and the default
command lists workflows.

## Before and after

```text
Before (fb4b6c2)                     After
README.md, .gitignore                README.md, .gitignore, justfile
ansible/                             infra/
  inventory.ini, ansible.cfg           inventory/hosts.yml, group_vars/
  playbooks/                           ansible/playbooks/, ansible.cfg, requirements.yml
terraform/nodes/node-mini1/            terraform/stacks/vn/
docs/                                apps/ (four application deployment boundaries)
  architecture/, inventory/          docs/
  decisions/, operations/              book.toml, src/SUMMARY.md, overview.md
  planning/                            src/getting-started/, concepts/, how-to/
                                       src/reference/, decisions/, roadmap.md
                                     tests/static/, integration/, reliability/
                                     .github/workflows/static.yml
```

## Gaps and dispositions

| Starting point | Refactor disposition |
| --- | --- |
| One physical-host directory and implicit local state | VN root uses the canonical placement group and explicit plan inputs. Canada is a separate operations scope pending approved Terraform resources |
| Ansible guest addresses mixed with inventory and baseline targeted all | Canonical IDs, private endpoint overlay, site/guest limits and play-specific groups. Baseline/Docker tasks retain their original behavior |
| Service settings and application release ownership unclear | Application boundaries and existing release controls documented. Runtime adoption of unmanaged specs is deferred |
| Documentation index, architecture pages and one-time audit overlapped | mdBook navigation, one platform overview, concept diagrams, separate evidence and runbooks. Original docs remain in Git history |
| No checked-in CI or offline tests at `fb4b6c2` | Read-only PR validation, separate live site checks and reliability procedures. The OpenBranch repository's CI remains under its own ownership |
| Runtime depends on manually configured PVE, LAN/tailnet, ingress and origin services | Ownership matrix distinguishes managed fields, observed control and proposed automation |

The local production state, provider install, private variables and backup files
were excluded from the isolated source checkout. Review the
[plan comparison](../how-to/terraform-migration.md) and
[roadmap](../roadmap.md) for the production blockers.

## Local verification

- `just test` passed with Python 3.12, the locked Terraform provider and
  Chromium. Four Ansible playbooks passed syntax and lint checks. The inventory
  check found three hypervisors, one on-demand worker and nine guests.
  Gitleaks reported zero findings in the Git-visible checkout. The mdBook built
  and all 15 Mermaid diagrams rendered.
- Both discovery and live check commands exercised the intended hosts at each
  site. Configuration targeting was checked offline, including a wrong-site
  target and a connection whose remote identity did not match. No configuration
  tasks ran during verification.
- Refreshed and no-refresh Terraform plans matched the corresponding legacy
  planned values. The existing state and state backup stayed byte-identical.
  The refreshed baseline plan required reconciliation before any apply. See the
  [drift report](configuration-drift.md) for the subsequent targeted retirement.
- GitHub-hosted CI, recovery drills, provider behavior after an actual HA move,
  and service availability over time remain unverified.
