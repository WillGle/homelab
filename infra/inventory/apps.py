"""Validate app declarations against physical inventory and build the release list."""

from pathlib import Path
import argparse
import re
import yaml
from catalog import BASE, OUT, UniqueLoader, load, require, table, validate

ROOT = BASE.parents[1]
FIELDS = set(
    "name owner environment guest host vmid image resources routes secrets volumes health recovery".split()
)


def check(apps, data, job=None):
    routes, names, rows = set(), set(), []
    for app in apps:
        require(set(app) == FIELDS, "Missing or unexpected application fields")
        name = app["name"]
        require(
            re.fullmatch("[a-z][a-z0-9-]*", name) and name not in names,
            "Invalid or duplicate name",
        )
        names.add(name)
        env = app["environment"]
        require(
            env in ("staging", "production") and (not job or job == env),
            "Wrong environment",
        )
        g = data["guests"][app["guest"]]
        host = data["disks"][g["disk"]]["node"]
        require(host == app["host"] and g["id"] == app["vmid"], "Wrong guest placement")
        require(g.get("app_environment") == env, f"{name}: guest not assigned to {env}")
        if env == "staging":
            require(
                host == "pve-hp-ryzen" and app["guest"] in {"stage", "platform"},
                "Unsafe staging target",
            )
        require(
            app["resources"]
            == dict(cores=g["cores"], ram_mib=g["ram"] * 1024, root_gib=g["root"]),
            "Guest limits differ from inventory",
        )
        require(app["volumes"] == g.get("mounts", {}), "Mount mismatch")
        require(
            re.fullmatch(r"[a-z0-9./:_-]+@sha256:[a-f0-9]{64}", app["image"]),
            "Pin an image digest",
        )
        require(
            all(
                isinstance(app[k], str) and app[k].strip()
                for k in ("owner", "health", "recovery")
            )
            and app["health"].startswith("/"),
            "Missing ownership, health or recovery",
        )
        require(
            isinstance(app["secrets"], list)
            and all(
                re.fullmatch(rf"bao:{env}/{name}/[a-z0-9_-]+", ref)
                for ref in app["secrets"]
            ),
            "Use app-scoped secret references only",
        )
        require(isinstance(app["routes"], list) and app["routes"], "Missing route")
        for route in app["routes"]:
            require(set(route) == {"domain", "path", "access", "port"}, "Invalid route")
            domain, path = route["domain"], route["path"]
            require(
                re.fullmatch(r"[a-z0-9-]+(?:\.[a-z0-9-]+)+", domain)
                and re.fullmatch(r"/(?:[a-z0-9_-]+/)*", path),
                "Invalid address",
            )
            require((domain, path) not in routes, "Duplicate route")
            routes.add((domain, path))
            require(
                route["access"] in ("public", "private", "owner", "sso")
                and type(route["port"]) is int
                and 0 < route["port"] < 65536,
                "Invalid access or port",
            )
            rows.append(
                (
                    name,
                    app["owner"],
                    env,
                    host,
                    g["id"],
                    domain + path,
                    route["access"],
                    route["port"],
                    app["health"],
                )
            )
    return rows


def check_secrets(app, compose):
    declared = compose.get("secrets", {})
    used = set()
    for service in compose["services"].values():
        for mount in service.get("secrets", []):
            key = mount if isinstance(mount, str) else mount["source"]
            require(key in declared, "Undefined Compose secret")
            used.add(key)
    expected = {f"bao:{app['environment']}/{app['name']}/{key}" for key in used}
    require(used == set(declared), "Unused Compose secret")
    require(
        sorted(app["secrets"]) == sorted(expected),
        "Secret references must match Compose mounts",
    )


def read_app(path):
    app = yaml.load(path.read_text(), Loader=UniqueLoader)
    require(path.parent.name == app["name"], "Directory and app name differ")
    compose = yaml.load(path.with_name("compose.yml").read_text(), Loader=UniqueLoader)
    require(
        app["image"] in [s.get("image") for s in compose["services"].values()],
        "Unknown image",
    )
    check_secrets(app, compose)
    return app


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--build", action="store_true")
    parser.add_argument("--staging", type=Path)
    args = parser.parse_args()
    data, hosts = load()
    validate(data, hosts)
    paths = sorted(ROOT.glob("apps/*/app.yml"))
    require(paths, "Missing declarations")
    rows = check([read_app(p) for p in paths], data)
    if args.staging:
        require(args.staging.resolve() in paths, "Unknown staging app")
        check([read_app(args.staging)], data, "staging")
    page = OUT / "releases.md"
    body = (
        "# Application routes\n\nGenerated from app.yml and Compose. This table shows intended access. "
        "Check the running service before granting access. Draw keeps drawings on the user's device and stores no server-side files.\n\n"
        + table(
            "App | Owner | Environment | Host | ID | Route | Access | Guest port | Health",
            rows,
        )
    )
    if args.build:
        page.write_text(body)
    else:
        require(page.read_text() == body, "Run just inventory-build")
