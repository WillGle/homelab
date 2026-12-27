# First local checks

## Install the tools

Work from the repository root on Linux with Git, Bash, OpenSSH and Python 3.12.
The CI toolchain uses Terraform 1.15.3, mdBook 0.5.2, mdbook-mermaid 0.17.0 and
Gitleaks 8.30.0. Install their release binaries on PATH. CI uses the same
[Python requirements](https://github.com/WillGle/homelab/blob/main/tests/static/requirements.txt)
and [Ansible collection](https://github.com/WillGle/homelab/blob/main/infra/ansible/requirements.yml).

```sh
python3 -m venv /tmp/plank-dev
. /tmp/plank-dev/bin/activate
python -m pip install -r tests/static/requirements.txt
ansible-galaxy collection install -r infra/ansible/requirements.yml
playwright install --with-deps chromium
```

## Run the checks

```sh
just
just status
just test
```

The first verification downloads the locked Terraform provider and renders the
book in headless Chromium. A compatible installed Chromium can be selected with
`PLANK_CHROMIUM`. Use `just docs` to build the book at `docs/book/index.html`.

## Check a live site

For live reads, copy the
[connection example](https://github.com/WillGle/homelab/blob/main/infra/inventory/connection.example.yml)
to a private file and replace endpoints for the selected site. Confirm each
SSH host key out of band and keep it in your known-hosts file. Use an existing
private LAN or Tailscale management path. The overlay need only provide
connection settings. The checked-in inventory owns groups and workload IDs.

```sh
just test-live vn /absolute/path/to/connections.yml
just test-live ca /absolute/path/to/connections.yml
```

## Before changing production

For an existing production installation, read the
[Terraform migration procedure](../how-to/terraform-migration.md) before using
`just plan`. Read [provisioning](../how-to/provisioning.md) for approved
configuration changes.
