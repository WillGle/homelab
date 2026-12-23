#!/usr/bin/env bash
set -euo pipefail

action=$1
site=$2
connections=$3
case "$site" in
    vn|ca) ;;
    *) echo "Unknown site '$site'. Use vn or ca." >&2; exit 2 ;;
esac
if [[ ! -f $connections || ! -r $connections ]]; then
    echo 'Provide a readable private Ansible connection inventory.' >&2
    exit 2
fi
connections=$(realpath -- "$connections")
cd infra/ansible
export ANSIBLE_HOST_KEY_CHECKING=True
inventory=(-i ../inventory/hosts.yml -i "$connections")
limit="site_$site:&proxmox:&always_on"
options=()
case "$action" in
    discover)
        umask 077
        output=$(mktemp -d "${TMPDIR:-/tmp}/plank-discovery.XXXXXX")
        echo "Private discovery logs: $output"
        options=(-e "discovery_dir=$output" -u root)
        play=discover
        ;;
    check-access)
        options=(-u root)
        play=check-access
        ;;
    backup)
        destination=$(realpath -e -- "$4")
        play=backup-openbranch
        limit="site_$site:&pve-mini"
        options=(-e "$(python3 -c 'import json, sys; print(json.dumps(dict(zip(
    ("backup_destination", "backup_mount", "backup_source"), sys.argv[1:], strict=True
))))' "$destination" "$5" "$6")")
        ;;
    probe-openbranch)
        play=check-openbranch
        limit="site_$site:&ca_hypervisors:&always_on"
        options=(-u root)
        ;;
    configure-ca-monitoring)
        play=configure-ca-monitoring
        limit="site_$site:&ca_guests:&monitoring-ca-01"
        if [[ -n ${4:-} ]]; then
            if [[ $4 != /* || ! -r $4 ]]; then
                echo 'Provide an absolute readable private vars file.' >&2
                exit 2
            fi
            options+=(-e "@$4")
        fi
        ;;
    configure)
        guest=$4
        if [[ ! $guest =~ ^[a-z0-9][a-z0-9-]*$ ]]; then
            echo 'Provide a single canonical guest name.' >&2
            exit 2
        fi
        case "$5" in
            baseline) play=01-baseline; group=guest_config ;;
            docker) play=02-docker; group=docker_hosts ;;
            *) echo 'Select baseline or docker.' >&2; exit 2 ;;
        esac
        limit="site_$site:&$group:&$guest"
        ;;
    node-monitoring)
        play=configure-node-monitoring
        options=(-u root)
        if [[ -n ${4:-} ]]; then
            if [[ $4 != /* || ! -r $4 ]]; then
                echo 'Provide an absolute readable private vars file.' >&2
                exit 2
            fi
            options+=(-e "@$4")
        fi
        ;;
    configure-lenovo-network)
        play=configure-lenovo-network
        limit="site_$site:&pve-lenovo-m920q"
        options=(-u root)
        if [[ -n ${4:-} ]]; then
            if [[ $4 != /* || ! -r $4 ]]; then
                echo 'Provide an absolute readable private vars file.' >&2
                exit 2
            fi
            options+=(-e "@$4")
        fi
        ;;
    check-network|configure-network)
        node=${4:-}
        if [[ ! $node =~ ^pve-[a-z0-9][a-z0-9-]*$ ]]; then
            echo 'Provide a single canonical Proxmox node name.' >&2
            exit 2
        fi
        play=configure-network
        limit="site_$site:&proxmox:&always_on:&$node"
        options=(-u root)
        if [[ $action == check-network ]]; then
            options+=(--check)
        fi
        ;;
    create-ca-monitoring)
        play=create-ca-monitoring-guest
        limit="site_$site:&ca_hypervisors"
        options=(-u root)
        ;;
    watchman)
        play=configure-watchman-ryzen
        limit="site_$site:&pve-hp-ryzen"
        options=(-u root)
        if [[ -n ${4:-} ]]; then
            if [[ $4 != /* || ! -r $4 ]]; then
                echo 'Provide an absolute readable private vars file.' >&2
                exit 2
            fi
            options+=(-e "@$4")
        fi
        ;;
    zot-cve)
        play=configure-zot-cve
        limit="site_$site:&pve-hp-ryzen"
        options=(-u root)
        ;;
    *) echo "Unknown Ansible action '$action'." >&2; exit 2 ;;
esac

# Ansible normally exits successfully for an unmatched limit.
selected=$(ansible -i ../inventory/hosts.yml "$limit" --list-hosts)
if ! [[ $selected =~ hosts\ \([1-9][0-9]*\) ]]; then
    echo "No canonical hosts match $limit." >&2
    exit 2
fi
if [[ $action == configure && $(awk 'NR > 1 {print $1}' <<< "$selected") != "$guest" ]]; then
    echo 'The configuration target must be exactly one canonical guest.' >&2
    exit 2
fi
with_connections=$(ansible "${inventory[@]}" "$limit" --list-hosts)
if [[ $selected != "$with_connections" ]]; then
    echo 'The connection inventory changes canonical target selection.' >&2
    exit 2
fi
exec ansible-playbook "${inventory[@]}" --limit "$limit" "${options[@]}" "playbooks/$play.yml"
