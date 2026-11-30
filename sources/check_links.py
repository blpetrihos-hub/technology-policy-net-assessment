"""Check that every URL and DOI in paper/references.json resolves.

Prints one line per reference: HTTP status, the citation key, and the page
title the server returned (so a link that resolves to the wrong page shows up).
Some publishers refuse automated requests (HTTP 403); those are listed
separately at the end and need to be opened by hand.

Usage:  python sources/check_links.py [key ...]
"""
import html
import json
import re
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import requests

ROOT = Path(__file__).parent.parent
UA = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
                  "(KHTML, like Gecko) Chrome/130.0 Safari/537.36",
    "Accept": "text/html,application/xhtml+xml,application/pdf;q=0.9,*/*;q=0.8",
    "Accept-Language": "en-US,en;q=0.9",
}


def check(ref):
    url = ref.get("URL") or ("https://doi.org/" + ref["DOI"])
    try:
        r = requests.get(url, headers=UA, timeout=45, allow_redirects=True, stream=True)
        body = b""
        if "html" in r.headers.get("content-type", ""):
            for chunk in r.iter_content(65536):
                body += chunk
                if len(body) > 400_000:
                    break
        r.close()
        m = re.search(rb"<title[^>]*>(.*?)</title>", body, re.S | re.I)
        title = html.unescape(m.group(1).decode("utf-8", "replace")).strip() if m else r.headers.get("content-type", "")
        return ref["id"], r.status_code, re.sub(r"\s+", " ", title)[:110], url
    except Exception as e:  # network errors are reported, not raised
        return ref["id"], "ERR", type(e).__name__, url


def main():
    refs = json.loads((ROOT / "paper" / "references.json").read_text(encoding="utf-8"))
    want = set(sys.argv[1:])
    refs = [r for r in refs if (r.get("URL") or r.get("DOI")) and (not want or r["id"] in want)]
    with ThreadPoolExecutor(8) as pool:
        results = list(pool.map(check, refs))
    bad = []
    for key, status, title, url in results:
        print(f"{status}  {key:22s} {title}")
        if status != 200:
            bad.append((key, status, url))
    print(f"\n{len(results) - len(bad)} of {len(results)} resolved with HTTP 200")
    for key, status, url in bad:
        print(f"  CHECK BY HAND  {status}  {key}  {url}")


if __name__ == "__main__":
    main()
