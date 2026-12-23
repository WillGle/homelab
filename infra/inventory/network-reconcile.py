#!/usr/bin/env python3
"""Check Mini and Ryzen management paths without changing the inventory."""

import argparse
from concurrent.futures import ThreadPoolExecutor
import ipaddress
import json
import shlex
from pathlib import Path
import subprocess


def output(*args):
    return subprocess.run(args, capture_output=True, text=True, timeout=10)


def inspect(name, settings, peer, neighbors):
    expected_mac = settings['node_network_uplink_mac'].lower()
    addresses = peer.get('TailscaleIPs', [])
    pinned_key = settings.get('node_ssh_host_key_alias') or next(
        (address for address in addresses if ipaddress.ip_address(address).version == 4),
        settings['ansible_host'],
    )
    dns = peer.get('DNSName', '').rstrip('.')
    if dns and dns.split('.')[0] != name:
        return name, {'status': 'unexpected MagicDNS name'}
    candidates = [dns, *addresses, settings['ansible_host']]
    for field in ('node_network_last_seen_address', 'node_network_address'):
        if settings.get(field):
            candidates.append(str(ipaddress.ip_interface(settings[field]).ip))
    candidates.extend(
        item['dst'] for item in neighbors
        if item.get('lladdr', '').lower() == expected_mac
        and ipaddress.ip_address(item['dst']).version == 4
    )
    probe = (
        'hostname -s && cat /sys/class/net/nic0/address && '
        'ip -j -4 addr show dev vmbr0 && ip -j -4 route show default'
    )
    failures = {}
    for host in dict.fromkeys(filter(None, candidates)):
        try:
            result = output(
                'ssh', '-o', 'BatchMode=yes', '-o', 'ConnectTimeout=3',
                '-o', 'StrictHostKeyChecking=yes', '-o', f'HostKeyAlias={pinned_key}',
                '-l', 'root', '--', host, probe,
            )
        except subprocess.TimeoutExpired:
            failures[host] = 'SSH probe timed out'
            continue
        if result.returncode:
            failures[host] = result.stderr.strip()
            continue
        actual_name, mac, links, routes = result.stdout.splitlines()
        if actual_name != name or mac.lower() != expected_mac:
            return name, {'status': 'identity mismatch', 'endpoint': host}
        lan = [
            f"{address['local']}/{address['prefixlen']}"
            for link in json.loads(links) for address in link['addr_info']
            if address['scope'] == 'global'
        ]
        proposal = {}
        if dns and host == dns and settings['ansible_host'] != dns:
            proposal.update(
                ansible_host=dns,
                node_ssh_host_key_alias=pinned_key,
                ansible_ssh_common_args=' '.join(filter(None, (
                    f'-o {shlex.quote(f"HostKeyAlias={pinned_key}")}',
                    settings.get('ansible_ssh_common_args'),
                ))),
            )
        if len(lan) == 1 and lan[0] != settings.get('node_network_last_seen_address'):
            proposal['node_network_last_seen_address'] = lan[0]
        return name, {
            'status': 'verified', 'endpoint': host, 'lan': lan,
            'default_routes': json.loads(routes), 'inventory_proposal': proposal,
        }
    return name, {'status': 'unreachable through known endpoints', 'attempts': failures}


def public_status():
    result = output(
        'curl', '--silent', '--show-error', '--max-time', '6',
        '--output', '/dev/null', '--write-out', '%{http_code}',
        'https://openbranch.link/blog',
    )
    return int(result.stdout) if result.returncode == 0 else 'unreachable'


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('inventory', type=Path)
    args = parser.parse_args()
    hosts = json.loads(args.inventory.read_text())['all']['hosts']
    names = ('pve-hp-ryzen', 'pve-mini')
    status = output('tailscale', 'status', '--json')
    peers = {}
    if status.returncode == 0:
        peers = {peer['HostName']: peer for peer in (json.loads(status.stdout).get('Peer') or {}).values()}
    neighbors = json.loads(output('ip', '-j', 'neigh').stdout)
    with ThreadPoolExecutor() as executor:
        public = executor.submit(public_status)
        checks = [
            executor.submit(inspect, name, hosts[name], peers.get(name, {}), neighbors)
            for name in names
        ]
        results = dict(check.result() for check in checks)
    print(json.dumps({'nodes': results, 'openbranch_blog_http': public.result()}, indent=2))
    return int(any(node['status'] != 'verified' for node in results.values()))


if __name__ == '__main__':
    raise SystemExit(main())
