"""Draw the picture that messaging and mail apps show when the site's link is shared.

    python site/make_card.py

Reads the title, subtitle and status from paper/paper.md and writes site/card.png
(1200 x 630). Uses the installed Edge through Playwright; nothing is downloaded.
build.py copies the picture into the site.
"""
from __future__ import annotations

import html
import re
from pathlib import Path

from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parent.parent
front = (ROOT / "paper" / "paper.md").read_text(encoding="utf-8").split("---", 2)[1]


def field(name: str) -> str:
    match = re.search(rf'(?m)^{name}:\s*"(.*)"\s*$', front)
    return html.escape(match.group(1)) if match else ""


PAGE = f"""<!DOCTYPE html><html><head><meta charset="utf-8"><style>
html, body {{ margin: 0; }}
body {{ width: 1200px; height: 630px; background: #fbfaf7; color: #1c2430; position: relative; overflow: hidden;
  font-family: "Segoe UI", Arial, sans-serif; }}
.edge {{ position: absolute; inset: 0 auto 0 0; width: 18px; background: #1f3a5f; }}
.in {{ position: absolute; inset: 70px 80px 60px 96px; display: flex; flex-direction: column; }}
.status {{ font-size: 24px; font-weight: 700; letter-spacing: .1em; text-transform: uppercase; color: #8c5f10; }}
h1 {{ font-family: "Palatino Linotype", Georgia, serif; font-size: 82px; line-height: 1.06; letter-spacing: -.015em;
  color: #1f3a5f; margin: 34px 0 30px; }}
.sub {{ font-family: "Palatino Linotype", Georgia, serif; font-size: 31px; line-height: 1.36; max-width: 33em; margin: 0; }}
.foot {{ margin-top: auto; padding-top: 22px; border-top: 2px solid #e2dfd6; font-size: 23px; color: #5b6573; }}
</style></head><body><div class="edge"></div><div class="in">
<div class="status">{field("status")}</div>
<h1>{field("title")}</h1>
<p class="sub">{field("subtitle")}</p>
<div class="foot">{field("preparedfor")}</div>
</div></body></html>"""

with sync_playwright() as play:
    browser = play.chromium.launch(channel="msedge")
    page = browser.new_page(viewport={"width": 1200, "height": 630}, device_scale_factor=1)
    page.set_content(PAGE)
    page.screenshot(path=str(ROOT / "site" / "card.png"))
    browser.close()
print("Wrote site/card.png")
