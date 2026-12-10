"""Compare the published website with the local build in docs/, file by file.

    python checks/live_check.py

Run from the repository root after a push. GitHub Pages takes a minute or two to update,
so the check retries for up to seven minutes before it reports a difference.
"""
import hashlib, time, requests
from pathlib import Path
BASE = "https://blpetrihos-hub.github.io/technology-policy-net-assessment/"
FILES = ["index.html", "sources.html", "GIAS_Technology_Policy_Net_Assessment.pdf", "assets/style.css", "assets/site.js", "assets/card.png", "figures/fig1_rd_shares.svg", "figures/fig4_mineral_refining.svg"]
def sha(b): return hashlib.sha1(b).hexdigest()[:10]
deadline = time.time() + 420
while True:
    rows, ok = [], True
    for f in FILES:
        local = Path("docs", f).read_bytes()
        r = requests.get(BASE + f, params={"t": int(time.time())}, timeout=30)
        same = r.status_code == 200 and sha(r.content) == sha(local)
        ok &= same
        rows.append((f, r.status_code, len(r.content), "match" if same else "DIFFERENT"))
    if ok or time.time() > deadline:
        break
    time.sleep(15)
for row in rows: print(*row)
print("live site matches local build:", ok)
root = Path("GIAS_Technology_Policy_Net_Assessment.pdf").read_bytes()
print("workspace PDF equals published PDF:", sha(root) == sha(Path("docs/GIAS_Technology_Policy_Net_Assessment.pdf").read_bytes()), len(root) // 1024, "KB")
