# Read-only infrastructure discovery

**Purpose and scope.** Owns the inventory refresh procedure. The 2026-11-29 baseline used SSH, Ansible raw for host identity/version, local Proxmox API GETs and bounded probes. See [inventory owners](../README.md) and [unknowns requiring follow-up](../planning/gap-analysis.md).

1. Record UTC time, repo commit and Terraform state serial. Use a private directory outside the worktree with `umask 077`. Check host keys before opening SSH. Use a temporary PVE host inventory with the three known endpoints. Keep guest configuration playbooks out of the discovery session.
2. Query each hypervisor and record errors individually. Use API GET or SSH. Run the commands below on the selected host. Use `smartctl -n standby` to avoid waking a drive for polling. Enumerate the GPU node only when it is available.
3. Query every guest, including stopped guests. Inspect configuration and day RRD. For running LXCs only, use `pct exec <vmid> --` with commands that read addresses, process and service status. Query Docker names, image references and mount metadata with narrow formats. Keep secret files, environment variables and unfiltered output out of Git.
4. Measure LAN and tailnet endpoints with a few `ping` and `tailscale ping` samples. Record order, path, variation and sample count. If checking transfers, fetch a small known static resource from an existing service with a rate and time cap. Test public HTTPS from outside the production site. Keep sustained throughput and restore testing scheduled separately.
5. Compare HCL, state ownership/selected attributes and runtime. Use `terraform state list` or extract selected non-secret fields from the local state copy. Audit differences in [drift](../planning/configuration-drift.md). Update inventory with sanitized observations and timestamps.

For an identity preflight, put the verified endpoints in a private INI group named `proxmox_discovery`. Use an operator configuration with host-key verification enabled:

```bash
ANSIBLE_HOST_KEY_CHECKING=True ansible -i /path/to/private-pve.ini proxmox_discovery -u root \
  --ssh-common-args='-o StrictHostKeyChecking=yes -o BatchMode=yes -o ConnectTimeout=6' \
  -m ansible.builtin.raw -a 'hostname && pveversion'
```

The raw module can label the command CHANGED. These two commands only read host identity and version.

| Domain | Commands and sources |
|---|---|
| Hardware | `dmidecode -t system -t slot -t 16 -t 17`, `lscpu`, `lspci -nnk`, `ethtool nic0`, `/sys/kernel/iommu_groups`, `nvidia-smi` when present |
| Storage | `lsblk -bo NAME,SIZE,TYPE,MODEL,TRAN,ROTA,FSTYPE,MOUNTPOINTS`, `findmnt`, `pvs`, `vgs`, `lvs -a`, `pvesm status`, `efibootmgr`, `/proc/mdstat`, `zpool status` |
| Hypervisor | `pveversion`, `pvecm status`, `ha-manager status`, `pvesh get /nodes/<node>/status`, `pvesh get /cluster/backup`, `pvesh get /cluster/replication`, `pvesh get /pools`, APT source files |
| Guest | `pvesh get /cluster/resources --type vm` and GET `/nodes/<node>/<lxc-or-qemu>/<vmid>/{config,status/current,rrddata}` with `--timeframe day` for RRD |
| Network | `ip -br addr`, IPv4/IPv6 route tables, `bridge link`, `bridge vlan`, `ethtool nic0`, `ss -lntu`, `pve-firewall status`, `tailscale status`, effective firewall and router policy |
| Data protection | Backup job/timer/cron inventory, manifest, archive member list and checksum against an existing adjacent digest |
