# Runs on Proxmox through Ansible raw. Results can contain private network data.
section() {
    printf '\n=== %s ===\n' "$1"
    shift
    timeout 25 "$@" 2>&1
    printf '=== exit %s ===\n' "$?"
}

section time date -u -Is
section identity hostname
section hardware dmidecode -t system -t slot -t 16 -t 17
section cpu lscpu
section pci lspci -nnk
section disks lsblk -bo NAME,SIZE,TYPE,MODEL,TRAN,ROTA,FSTYPE,MOUNTPOINTS
section health sh -c 'for disk in $(lsblk -dnpo NAME,TYPE | awk '\''$2=="disk" {print $1}'\''); do
    printf "\n%s\n" "$disk"
    timeout 6 smartctl -n standby -H -A "$disk"
    printf "SMART exit %s\n" "$?"
done'
section mounts findmnt -o TARGET,SOURCE,FSTYPE
section lvm lvs -a -o lv_name,vg_name,lv_size,segtype,data_percent,metadata_percent,devices
section raid cat /proc/mdstat
section zfs zpool status
section version pveversion
section kernel uname -r
section cluster pvecm status
section ha ha-manager status
section storage pvesm status
section backups pvesh get /cluster/backup --output-format json
section replication pvesh get /cluster/replication --output-format json
section node pvesh get "/nodes/$(hostname)/status" --output-format json
section node_rrd pvesh get "/nodes/$(hostname)/rrddata" --timeframe day --output-format json
section addresses ip -br addr
section routes sh -c 'ip route; ip -6 route'
section bridges sh -c 'bridge link; bridge vlan; ip -d link show type bridge'
section network_mode grep -E '^(iface|auto) ' /etc/network/interfaces
section ethernet ethtool nic0
section firewall pve-firewall status
section nftables systemctl is-active nftables proxmox-firewall
section firewall_policy sh -c 'iptables -S | grep "^\(-P\|.*FORWARD\)"; ip6tables -S | grep "^\(-P\|.*FORWARD\)"'
section tailscale tailscale status --json
section tailscale_routes sh -c 'tailscale debug prefs | python3 -c '\''import json,sys; p=json.load(sys.stdin); print({k:p.get(k) for k in ("AdvertiseRoutes","RouteAll")})'\'''
section guests pvesh get /cluster/resources --type vm --output-format json
for kind in lxc qemu; do
    base="/nodes/$(hostname)/$kind"
    ids=$(pvesh get "$base" --output-format json | python3 -c 'import json,sys; print(*(row["vmid"] for row in json.load(sys.stdin)))')
    for id in $ids; do
        section "$kind $id config" pvesh get "$base/$id/config" --output-format json
        section "$kind $id status" pvesh get "$base/$id/status/current" --output-format json
        section "$kind $id day RRD" pvesh get "$base/$id/rrddata" --timeframe day --output-format json
    done
done
