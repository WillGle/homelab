# Platform services

Use this Compose stack to test OpenCloud, Zot and Forgejo on Ryzen. The
services listen on VM loopback. Forward ports 9431, 5050 and 3300 over
SSH to reach them. Use separate storage, credentials and DNS for
production.

The staging VM is `platform-stage` (VM 110). It uses 2 vCPU, 4 GiB RAM
and a 40 GiB disk on Ryzen's `local-lvm`. Use the guest's verified SSH
host key and private connection details for port forwarding.

| Service | Local address | Staging storage |
|---|---|---|
| OpenCloud | https://localhost:9431 | Docker volumes on the VM SSD. The local certificate is self-signed |
| Zot registry | http://localhost:5050 | Docker volume on the VM SSD. Use the registry account from the private htpasswd file and publish OCI manifests |
| Forgejo | http://localhost:3300 | SQLite and repositories on the VM SSD. Use Git over HTTP through the SSH tunnel |

## Service map

| Service | Running now | Production plan | Data to back up |
|---|---|---|---|
| OpenCloud | Ryzen VM 110 | Mini. Put file data on the planned two-disk RAID 1. Keep the app, metadata and configuration on SSD | File data, metadata and configuration as one restore point |
| Zot | Ryzen VM 110 | Choose a host after measuring registry growth and Mini's spare capacity. Keep the registry private | Image blobs and manifests, registry configuration and credentials |
| Forgejo | Ryzen VM 110 | Choose a host after measuring repository growth and Mini's spare capacity. Keep Git access private | Repositories, SQLite database, configuration and mirror credentials |
| CI | GitHub-hosted Actions | Verify branch-scoped sync before automating it. Require administrator approval before deploying to production | Workflows in Git and the approved release revision |

The three staging services share 2 vCPU, 4 GiB RAM and 40 GiB SSD.
Mini's current plan leaves about 4 GiB of usable RAM outside guest
limits after CT 102 stops. OpenCloud's proposed 2 GiB would leave about
2 GiB for the host and other workloads. Measure peak use before placing
Zot or Forgejo there. Ryzen stays available for staging and recovery.

A developer pushes to Forgejo. The approved branch sync sends the commit
to GitHub, where Actions builds and tests it. Deploy the tested revision
to staging on Ryzen. Where a release uses an OCI image, test pulling
the exact digest from Zot before production uses it. The smoke test
verified GitHub CI and Zot separately. Publishing from hosted CI to
private Zot still needs a delivery path.

Copy this directory into the staging VM. Set `OPENCLOUD_ADMIN_PASSWORD`
in a private `.env` file. Create `zot.htpasswd` with a bcrypt entry and
make it readable by the Zot container. Run `docker compose up -d`.
Create the Forgejo administrator through the Forgejo CLI in the running
container. Public registration is disabled.

```sh
ssh -NT \
  -L 127.0.0.1:9431:127.0.0.1:9431 \
  -L 127.0.0.1:9441:127.0.0.1:9441 \
  -L 127.0.0.1:8443:127.0.0.1:8443 \
  -L 127.0.0.1:5050:127.0.0.1:5050 \
  -L 127.0.0.1:3300:127.0.0.1:3300 debian@STAGING_HOST
```

## CI

On 23 December, GitHub main for OpenBranch contained only the Foundation
workflow. It runs tests on a GitHub-hosted runner. The release and deploy
files in the local checkout were untracked. See the [verified workflow
record](../../docs/src/how-to/deployment.md#current-workflows).

Forgejo and Zot run on VM 110 for staging. The proposed design uses
Forgejo as the source and Zot as the private image registry. A hosted
runner cannot push directly to the VM loopback listener. Use a private
transfer step and verify the image digest at both ends before promotion.

### Proposed mirror

Configure a push mirror for each
selected repository to a private GitHub repository. Use a credential
scoped to the mirror destination with permission to update its Git refs
and workflow files. Keep the GitHub workflow in the Forgejo repository
with a push trigger and a GitHub-hosted runner such as `ubuntu-24.04`.
Push a test commit and check that the mirror and workflow finish. Keep
production deployment approval restricted to administrator accounts.

`WillGle/open-branch` is the GitHub destination. The staging test used
the `platform-staging-ci-smoke` branch on both servers. The operator
fetched the commit from the private Forgejo test repo, then pushed that
commit to the exact GitHub branch without force or tags. The GitHub-hosted
smoke workflow passed. GitHub's `main` stayed at the same commit.

Forgejo push mirrors can force-update or remove refs. The staging test
used a manual, branch-scoped sync. Before automating it, choose a
credential and controls that limit writes to the intended ref. The
production release workflow stays separate.

## Production storage

The two 500 GB disks on Mini are assigned to RAID 1 for OpenCloud file
data. Verify the intended disk identities and existing backups before
creating the array. Keep OpenCloud metadata and configuration, Zot
blobs and Forgejo repositories on SSD. Verify OpenCloud storage layout,
ownership and backup coverage before switching to the mirror.

## Registry coverage

On 23 December, the Ryzen timer was active and the latest collection
succeeded. Prometheus reported one scanned tag and zero Critical findings.
The running OpenBranch web, worker and database image IDs matched
neither the tagged manifests nor their config digests. The scan does
not cover those production images.

Run `python3 infra/rollout/registry_coverage.py` from the repository root.
It reads the running IDs twice and compares them with the tagged OCI
indexes and manifests on VM 110. A config match alone is insufficient.
The command returns a nonzero status if any manifest is unconfirmed.
A match establishes registry presence only. Verify a fresh scan of that
exact artifact before using the result for a release decision.

The proposed zero-tag alert waits ten minutes before firing. Check the
registry inventory and scanner permissions if it fires. The operator
tested synthetic alert and recovery events with promtool. The new rule
has not been loaded on Ryzen.

## CVE alerts

Zot uses Trivy to scan stored images. It checks for database updates
every two hours. On Ryzen, a systemd timer checks all Zot repository
tags every ten minutes. Node Exporter sends scan results to Prometheus.
Alertmanager groups Critical findings and uses the existing email route.
If scanning fails, the last successful result stays in place and a
separate alert reports that the results are stale.

After applying the Zot configuration on VM 110, run
`just configure-zot-cve <private-connections>` to install the collector,
timer and alert rules on Ryzen. The collector reaches the VM through the
QEMU guest agent and queries the registry on VM loopback. The registry
password stays in the guest.

Coverage includes tagged images in Zot. Libraries and images outside Zot,
along with host packages, need their own advisory or scanning sources.
For a newly published CVE, detection depends on when it reaches Trivy's
database and when Zot and the collector next run.

The first completed staging scan checked one tagged image and found no
Critical CVEs. Prometheus received the scan result. The alert rules
passed a test with sample data. The operator received the stale-scan
email. A live Critical CVE email has yet to be tested.

## Single sign-on

Kanidm runs on Ryzen VM 110. It uses its own database volume and a
staging TLS certificate for `idm.stage.test`. Forward port 8443 over SSH,
resolve `idm.stage.test` to `127.0.0.1` on your workstation and trust the
staging CA there. The CA private key stays outside the VM.

Start Kanidm with `compose.yml` and `compose.sso.yml`. Add each
application as an OIDC client in Kanidm. Grant scopes only to the
staging access group. Keep the client secrets out of the repository.

| Client | Type | Allowed redirects |
|---|---|---|
| `forgejo` | Confidential | `http://localhost:3300/user/oauth2/Kanidm/callback` |
| `opencloud` | Public with PKCE | `https://localhost:9441/oidc-callback.html` and `https://localhost:9441/oidc-silent-redirect.html` |

Enable strict redirect matching. Give the staging group the `openid`,
`profile` and `email` scopes for each client. Forgejo uses the discovery
URL at `https://idm.stage.test:8443/oauth2/openid/forgejo/.well-known/openid-configuration`.

| Application | Kanidm client | Sign-in |
|---|---|---|
| Forgejo | Confidential `forgejo` | Choose Kanidm on the login page. Link an existing Forgejo account on first sign-in. A fresh browser sign-in passed after linking |
| OpenCloud SSO test | Public `opencloud` | Use the separate OpenCloud instance from `compose.opencloud-sso.yml` on port 9441. Browser sign-in and access to the personal space passed |
| Zot | Registry account | Docker clients and the scanner use the registry credential |

Back up the Kanidm database and its TLS files before using it for
production sign-in. Use the permanent production hostname before
enrolling passkeys or connecting production applications.
