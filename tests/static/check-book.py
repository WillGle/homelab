"""Reject broken local mdBook links and unexpected publication artifacts."""

from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import unquote, urlsplit

root = Path("docs/book").resolve()
allowed = {".html", ".css", ".js", ".svg", ".png", ".woff2", ".txt", ".drawio"}


class Links(HTMLParser):
    def handle_starttag(self, tag, attrs):
        for key, value in attrs:
            if key not in ("src", "href") or not value:
                continue
            url = urlsplit(value)
            if url.scheme or url.netloc or not url.path:
                continue
            path = unquote(url.path)
            base = root if path.startswith("/") else self.page.parent
            target = (base / path.lstrip("/")).resolve()
            if target.is_dir():
                target /= "index.html"
            if not target.is_relative_to(root) or not target.is_file():
                raise SystemExit(f"Broken link in {self.page.name}: {path}")


if not (root / "index.html").is_file():
    raise SystemExit("Missing mdBook index")
for item in root.rglob("*"):
    if item.is_symlink():
        raise SystemExit("Refusing to publish symlinks")
    if item.is_dir() or item.name == ".nojekyll":
        continue
    if item.suffix not in allowed or not item.is_file():
        raise SystemExit(f"Unexpected file in mdBook output: {item.name}")
    if item.suffix == ".html":
        parser = Links()
        parser.page = item
        parser.feed(item.read_text())
        parser.close()
print("Verified mdBook publication files and local links.")
