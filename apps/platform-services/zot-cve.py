#!/usr/bin/env python3
"""Scan the staging registry and publish results to the Ryzen textfile collector."""

import base64
from datetime import datetime, timezone
import json
import os
from pathlib import Path
import re
import socket
import subprocess
import sys
import tempfile
import time
from urllib.parse import quote, urljoin, urlsplit
from urllib.request import Request, urlopen

REGISTRY = "http://127.0.0.1:5050"
OUTPUT = Path("/var/lib/prometheus/node-exporter/zot-cve.prom")
QUERY = """
query ($image: String!, $offset: Int!) {
  CVEListForImage(image: $image, severity: "CRITICAL",
                  requestedPage: {limit: 100, offset: $offset}) {
    CVEList { Id Severity }
    Page { TotalCount }
  }
}
"""


def scan():
    if socket.gethostname().split(".")[0] != "platform-stage":
        raise RuntimeError("The guest is not platform-stage")
    volume = subprocess.check_output(
        ["docker", "volume", "inspect", "--format", "{{.Mountpoint}}", "platform-services_zot-data"],
        text=True, timeout=10,
    ).strip()
    db = Path(volume) / "_trivy" / "db" / "metadata.json"
    updated = datetime.fromisoformat(json.loads(db.read_text())["UpdatedAt"])
    age = (datetime.now(timezone.utc) - updated).total_seconds()
    if not 0 <= age <= 48 * 3600:
        raise RuntimeError("Trivy vulnerability database is older than 48 hours or has an invalid date")
    config = Path("/home/debian/platform-services/.env").read_text()
    password = dict(row.split("=", 1) for row in config.splitlines() if "=" in row)["ZOT_PASSWORD"]
    auth = "Basic " + base64.b64encode(f"registry:{password}".encode()).decode()

    def request(path, payload=None):
        url = urljoin(REGISTRY, path)
        if urlsplit(url)[:2] != urlsplit(REGISTRY)[:2]:
            raise ValueError("Registry pagination left the local endpoint")
        body = None if payload is None else json.dumps(payload).encode()
        req = Request(url, data=body, headers={"Authorization": auth, "Content-Type": "application/json"})
        with urlopen(req, timeout=90) as result:
            return json.load(result), result.headers.get("Link", "")

    def pages(path, key):
        seen = set()
        while path:
            if path in seen:
                raise ValueError("Registry pagination repeated a page")
            seen.add(path)
            parsed, link = request(path)
            yield from parsed[key] or []
            next_page = re.search(r'<([^>]+)>;\s*rel="?next"?', link)
            path = next_page[1] if next_page else None

    images = 0
    findings = set()
    for repository in sorted(set(pages("/v2/_catalog?n=100", "repositories"))):
        for tag in sorted(set(pages(f"/v2/{quote(repository, safe='/')}/tags/list?n=100", "tags"))):
            image = f"{repository}:{tag}"
            offset = 0
            while True:
                answer, _ = request("/v2/_zot/ext/search", {
                    "query": QUERY, "variables": {"image": image, "offset": offset},
                })
                if answer.get("errors"):
                    raise RuntimeError(f"Zot could not scan {image}: {answer['errors'][0]['message']}")
                page = answer["data"]["CVEListForImage"]
                results = page["CVEList"] or []
                findings.update((image, cve["Id"]) for cve in results if cve["Severity"].upper() == "CRITICAL")
                offset += len(results)
                if offset >= page["Page"]["TotalCount"]:
                    break
                if not results:
                    raise RuntimeError(f"Unexpected empty CVE page for {image}")
            images += 1
    return {"images": images, "findings": sorted(findings)}


def collect():
    completed = subprocess.run(
        ["qm", "guest", "exec", "110", "--timeout", "270", "--pass-stdin", "1", "--", "python3", "-", "--guest"],
        input=Path(__file__).read_text(), text=True, capture_output=True, check=True, timeout=290,
    )
    response = json.loads(completed.stdout)
    if not response.get("exited") or response.get("exitcode") != 0 or response.get("out-truncated"):
        raise RuntimeError(response.get("err-data") or "Zot scan did not return a complete result")
    scan_result = json.loads(response["out-data"])

    def label(value):
        return value.replace("\\", "\\\\").replace('"', '\\"').replace("\n", "\\n")

    lines = [
        f"plank_zot_scan_success_timestamp_seconds {int(time.time())}",
        f"plank_zot_scanned_images {scan_result['images']}",
    ]
    for image, cve in scan_result["findings"]:
        lines.append(f'plank_zot_critical_cve{{image="{label(image)}",cve="{label(cve)}"}} 1')
    with tempfile.NamedTemporaryFile(dir=OUTPUT.parent, mode="w", delete=False) as temp:
        temporary = Path(temp.name)
        try:
            temp.write("\n".join(lines) + "\n")
            temp.flush()
            os.chmod(temporary, 0o644)
            os.replace(temporary, OUTPUT)
        finally:
            temporary.unlink(missing_ok=True)
    print(f"Scanned {scan_result['images']} tags. Critical findings: {len(scan_result['findings'])}.")


if __name__ == "__main__":
    if sys.argv[1:] == ["--guest"]:
        print(json.dumps(scan()))
    else:
        collect()
