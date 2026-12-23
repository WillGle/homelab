"""Read Cloudflare configuration without printing credentials or account data."""

import json
import os
from pathlib import Path
import re
from urllib.error import HTTPError, URLError
from urllib.request import HTTPRedirectHandler, Request, build_opener


class NoRedirect(HTTPRedirectHandler):
    def redirect_request(self, *args):
        return None


def credential(name="CLOUDFLARE_API_TOKEN"):
    value = os.getenv(name)
    if value:
        return value
    source = Path(__file__).resolve().parents[2] / ".env"
    if source.is_symlink() or source.stat().st_mode & 0o077:
        raise SystemExit("Restrict .env permissions before use")
    values = [
        line.partition("=")[2].strip().strip("\"'")
        for line in source.read_text().splitlines()
        if line.startswith(name + "=")
    ]
    if len(values) != 1 or not values[0]:
        raise SystemExit(f"Expected one value for {name}")
    return values[0]


def check(get):
    ready = True
    for zone, hostname in (
        ("gleworks.io.vn", "draw.gleworks.io.vn"),
        ("openbranch.link", "openbranch.link"),
    ):
        zones = get(zone, "/zones?name=" + zone)
        if not zones or len(zones) != 1 or zones[0]["name"] != zone:
            print(zone, "zone unavailable")
            ready = False
            continue
        zid = zones[0]["id"]
        aid = zones[0]["account"]["id"]
        if not all(re.fullmatch("[a-f0-9]{32}", item) for item in (zid, aid)):
            raise SystemExit("Invalid zone or account identifier")
        records = get(hostname + " DNS", f"/zones/{zid}/dns_records?name={hostname}")
        if not records or not any(
            r["name"] == hostname and r.get("proxied") is True for r in records
        ):
            print(hostname, "proxied record unverified")
            ready = False
        if zone != "gleworks.io.vn":
            continue
        base = f"/accounts/{aid}/"
        for label, endpoint in (
            ("Access organization", "access/organizations"),
            ("Access identity providers", "access/identity_providers"),
            ("Access apps", "access/apps"),
            ("Tunnels", "cfd_tunnel?is_deleted=false"),
        ):
            result = get(label, base + endpoint)
            if label == "Access apps":
                if not isinstance(result, list):
                    print(label, "unavailable")
                    ready = False
                    continue
                draw_apps = [
                    a
                    for a in result
                    if a.get("domain") == hostname
                    or str(a.get("domain", "")).startswith(hostname + "/")
                ]
                absent = not draw_apps
                print("Draw Access application absent", absent)
                ready &= absent
                continue
            if not result:
                print(label, "unavailable or empty")
                ready = False
                continue
            if label == "Tunnels":
                matched = False
                for tunnel in result:
                    tid = tunnel["id"]
                    if not re.fullmatch("[a-f0-9-]{36}", tid) or not any(
                        r.get("content", "").rstrip(".") == tid + ".cfargotunnel.com"
                        for r in records or []
                    ):
                        continue
                    cfg = get(
                        "Draw tunnel configuration",
                        base + f"cfd_tunnel/{tid}/configurations",
                    )
                    rules = (cfg or {}).get("config", {}).get("ingress", [])
                    matched = any(
                        r.get("hostname") == hostname
                        and not r.get("path")
                        and r.get("service") == "http://127.0.0.1:80"
                        for r in rules
                    )
                print("Draw tunnel route found", matched)
                ready &= matched
    return ready


def main():
    token = credential()
    opener = build_opener(NoRedirect)

    def get(label, path):
        req = Request(
            "https://api.cloudflare.com/client/v4" + path,
            headers={"Authorization": "Bearer " + token},
        )
        try:
            with opener.open(req, timeout=10) as response:
                doc = json.load(response)
        except HTTPError as error:
            print(label, "HTTP", error.code)
            return None
        except (URLError, TimeoutError, ValueError):
            print(label, "request failed")
            return None
        if (
            not doc.get("success")
            or doc.get("result_info", {}).get("total_pages", 1) > 1
        ):
            print(label, "incomplete response")
            return None
        print(label, "readable")
        return doc["result"]

    if not check(get):
        raise SystemExit("Cloudflare checks incomplete. Keep Draw storage disabled.")
    print("Draw has no Access application. Verify device-only export separately.")


if __name__ == "__main__":
    main()
