"""Check the canonical Ansible inventory and local Markdown destinations."""

import json
from pathlib import Path
import re
import subprocess
import sys
from urllib.parse import unquote

ROOT = Path(__file__).resolve().parents[2]
BOOK = ROOT / "docs/src"
REPO_URL = "https://github.com/WillGle/homelab/"
LINK = re.compile(r"\]\(([^)\s]+)\)")
FENCE = re.compile(r"^\s*```[^\n]*\n.*?^\s*```\s*$", re.MULTILINE | re.DOTALL)
HEADING = re.compile(r"^#{1,6}\s+(.+?)\s*$", re.MULTILINE)


def require(condition, description):
    if not condition:
        raise SystemExit(description)


def check_inventory(path):
    inventory = json.loads(path.read_text())
    variables = inventory["_meta"]["hostvars"]

    def hosts(group):
        optional = {"ungrouped", "plank_provisioning", "vn_candidates", "ca_candidates"}
        if group in optional and group not in inventory:
            return set()
        direct = set(inventory[group].get("hosts", []))
        return direct.union(*(hosts(child) for child in inventory[group].get("children", [])))

    vn, ca = hosts("site_vn"), hosts("site_ca")
    require(vn and ca and not vn & ca, "Sites must be nonempty and disjoint.")
    require(vn | ca == hosts("all"), "Every canonical host needs a site.")
    hypervisors = hosts("proxmox")
    always_on, on_demand = hosts("always_on"), hosts("on_demand")
    require(hypervisors == always_on and hypervisors & vn and hypervisors & ca,
            "Discovery must cover always-on hypervisors in both sites.")
    require(on_demand == hosts("accelerated_compute") and on_demand and on_demand <= vn,
            "Accelerated compute must have a Vietnam on-demand identity.")
    require(not on_demand & (always_on | hosts("availability_critical")),
            "On-demand capacity cannot be an always-on or availability-critical dependency.")
    candidates = hosts("plank_provisioning")
    require(not candidates & (hypervisors | on_demand) and candidates <= vn | ca,
            "Provisioning candidates must be unplaced and separate from active hardware.")
    assigned = set()
    for host in hypervisors | on_demand | candidates:
        values = variables[host]
        site = "vn" if host in vn else "ca"
        role = values.get("hardware_role")
        lifecycle = values.get("hardware_lifecycle")
        require(values.get("hardware_failure_domain") == site, "Hardware failure domain must match the site.")
        require(role in ({"production", "local-recovery", "accelerated"} if site == "vn"
                         else {"observability-dr"}), "Hardware capability must match the site.")
        if host in candidates:
            require(role != "accelerated" and lifecycle == "candidate"
                    and values.get("hardware_placement") == [], "Candidates must be unplaced.")
        else:
            require(role not in assigned and lifecycle == ("documented" if host in on_demand else "deployed")
                    and bool(values.get("hardware_placement")), "Active capabilities must be distinct and placed.")
            require((role == "accelerated") == (host in on_demand), "Accelerated compute must stay on demand.")
            assigned.add(role)
        require(not {"hardware_id", "disk_id", "nic_mac", "plank_hardware_uuid"} & values.keys(),
                "Private hardware IDs must stay in the protected provisioning overlay.")
    placement = hosts("terraform_vn_lxc_placement")
    require(len(placement) == 1 and placement <= hypervisors & vn and not placement & candidates,
            "The current Terraform root requires one Vietnam hypervisor.")
    vn_guests, ca_guests = hosts("vn_guests"), hosts("ca_guests")
    require(vn_guests <= vn and ca_guests <= ca, "Guest groups must match their sites.")
    guests = vn_guests | ca_guests
    require(hosts("docker_hosts") <= hosts("guest_config") <= guests,
            "Guest configuration groups must contain only managed guest targets.")
    require(not hosts("production") & hosts("staging"), "Production and staging must be disjoint.")
    for group in ("production", "staging", "platform_services", "availability_critical"):
        require(hosts(group) <= guests, f"{group} must contain only guests.")
    for site_guests in (vn_guests, ca_guests):
        vmids = [variables[host].get("vmid") for host in site_guests]
        require(all(isinstance(vmid, int) and vmid >= 100 for vmid in vmids)
                and len(vmids) == len(set(vmids)), "Guest IDs must be valid and unique per site.")
        resources = [variables[host]["terraform_resource"] for host in site_guests
                     if "terraform_resource" in variables[host]]
        require(len(resources) == len(set(resources)),
                "Each managed Terraform resource needs one canonical guest identity per site.")
    require(all("ansible_host" not in values for values in variables.values()),
            "Private connection endpoints must stay out of canonical inventory.")
    print(f"Inventory validated: {len(hypervisors)} hypervisors, {len(on_demand)} on-demand worker, {len(guests)} guests.")


def slug(heading):
    return re.sub(r"[^\w -]", "", heading.lower()).replace(" ", "-")


def check_links():
    visible = subprocess.check_output(
        ["git", "ls-files", "-z", "--cached", "--others", "--exclude-standard", "--", "*.md"], cwd=ROOT
    )
    pages = sorted({ROOT / path for path in visible.decode().split("\0")
                    if path and (ROOT / path).is_file()})
    summary = (BOOK / "SUMMARY.md").read_text()
    chapter_paths = {BOOK / unquote(match) for match in LINK.findall(summary)}
    require(set(BOOK.rglob("*.md")) - {BOOK / "SUMMARY.md"} == chapter_paths,
            "mdBook SUMMARY and chapter files must match.")

    errors = []
    for page in pages:
        for href in LINK.findall(FENCE.sub("", page.read_text())):
            path, _, anchor = unquote(href).partition("#")
            if path.startswith((REPO_URL + "blob/main/", REPO_URL + "tree/main/")):
                target = ROOT / path.removeprefix(REPO_URL).split("/", 2)[2]
            elif "://" in path or path.startswith("mailto:"):
                continue
            else:
                target = (page.parent / path).resolve() if path else page
            if not target.exists():
                errors.append(f"{page.relative_to(ROOT)} -> {href}")
            elif anchor and target.suffix == ".md":
                anchors = {slug(heading) for heading in HEADING.findall(FENCE.sub("", target.read_text()))}
                if anchor.lower() not in anchors:
                    errors.append(f"{page.relative_to(ROOT)} -> {href}")
    require(not errors, "Broken local links:\n" + "\n".join(errors))
    print(f"Local Markdown links validated across {len(pages)} files.")


check_inventory(Path(sys.argv[1]))
check_links()
