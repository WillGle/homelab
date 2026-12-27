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
        if page.locator(".diagram-expand").count() != expected:
            raise SystemExit(f"Missing diagram controls in {relative}")
        for index, diagram in enumerate(page.locator("main .mermaid > svg").all(), 1):
            collision = diagram.evaluate("""svg => {
                const labels = [...svg.querySelectorAll('.nodeLabel, .edgeLabel p, .cluster-label span')]
                    .filter(label => label.textContent.trim());
                for (const [i, first] of labels.entries()) {
                    const a = first.getBoundingClientRect();
                    for (const second of labels.slice(i + 1)) {
                        if (first.contains(second) || second.contains(first)) continue;
                        const b = second.getBoundingClientRect();
                        if (Math.min(a.right, b.right) > Math.max(a.left, b.left) + 0.2 &&
                            Math.min(a.bottom, b.bottom) > Math.max(a.top, b.top) + 0.2) {
                            return [first.textContent, second.textContent];
                        }
                    }
                }
            }""")
            if collision:
                raise SystemExit(f"Overlapping labels in {relative} diagram {index}: {collision}")

        if not total:
            page.locator(".diagram-expand").first.click()
            viewer = page.get_by_role("dialog", name="Expanded diagram")
            drawing = viewer.locator("svg")
            initial = drawing.bounding_box()["width"]
            viewer.get_by_role("button", name="Zoom in").click()
            if drawing.bounding_box()["width"] <= initial:
                raise SystemExit("Diagram zoom failed")
            viewer.get_by_role("button", name="Fit").click()
            if abs(drawing.bounding_box()["width"] - initial) > 1:
                raise SystemExit("Diagram fit failed")
            page.keyboard.press("Escape")
            page.wait_for_function(
                "(n) => document.querySelectorAll('main .mermaid > svg').length === n",
                arg=expected,
            )
        total += expected
    browser.close()
if not total:
    raise SystemExit("No architecture diagrams were rendered.")
print(f"Rendered {total} Mermaid diagrams in the mdBook.")
