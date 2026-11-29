"""Render each Mermaid chapter in headless Chromium and require one SVG per block."""

import os
from pathlib import Path
import re

from playwright.sync_api import sync_playwright

docs = Path("docs")
total = 0
with sync_playwright() as playwright:
    browser = playwright.chromium.launch(executable_path=os.getenv("PLANK_CHROMIUM"))
    page = browser.new_page()
    for source in sorted((docs / "src").rglob("*.md")):
        expected = len(re.findall(r"^```mermaid\s*$", source.read_text(), re.MULTILINE))
        if not expected:
            continue
        relative = source.relative_to(docs / "src").with_suffix(".html")
        page.goto((docs / "book" / relative).resolve().as_uri())
        page.wait_for_function(
            "(count) => document.querySelectorAll('.mermaid > svg').length === count",
            arg=expected,
        )
        if page.locator(".mermaid .error-icon, .mermaid .error-text").count():
            raise SystemExit(f"Mermaid parser error in {relative}")
        total += expected
    browser.close()
if not total:
    raise SystemExit("No architecture diagrams were rendered.")
print(f"Rendered {total} Mermaid diagrams in the mdBook.")
