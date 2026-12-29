# Set up a workstation

Run these commands from the repository root. The local checks work
without access to the Proxmox hosts.

## Install the tools

Start with Linux, Git, Bash, OpenSSH, `just` and Python 3.12.
Add these tools to your `PATH` to match the automated checks.

| Tool | Version | Used for |
| --- | --- | --- |
| Terraform | 1.15.3 | Infrastructure checks |
| mdBook | 0.5.2 | Building this handbook |
| mdbook-mermaid | 0.17.0 | Rendering diagrams |
| Gitleaks | 8.30.0 | Checking for exposed secrets |

Install the Python packages, Ansible collection and browser in this order.
Keep the existing `plank` names in paths and environment variables.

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

1. Copy the [connection example](https://github.com/WillGle/homelab/blob/main/infra/inventory/connection.example.yml) to a private file outside Git.
2. Fill in the addresses for one site. Keep host names and groups in the shared inventory.
3. Verify SSH host keys through a trusted channel and save them in `known_hosts`.
4. Connect over the private LAN or Tailscale. Run the command for your site.

```sh
just test-live vn /absolute/path/to/connections.yml
just test-live ca /absolute/path/to/connections.yml
```

## Before changing production

For an existing production installation, read the
[Terraform migration procedure](../how-to/terraform-migration.md) before using
`just plan`. Read [provisioning](../how-to/provisioning.md) for approved
configuration changes.
