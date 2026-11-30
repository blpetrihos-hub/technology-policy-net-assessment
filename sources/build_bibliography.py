"""Build paper/references.json (CSL JSON) from verified sources.

Journal articles and university-press books are pulled from the DOI registry
by content negotiation, so author names, volumes and pages come from the
publisher's own record rather than being typed by hand. Reports and official
documents are listed in sources/manual_references.json; each of those was
opened at its URL during research (see sources/source_log.md).

Usage:  python sources/build_bibliography.py
Output: paper/references.json
"""
import json
import re
import time
from pathlib import Path

import requests

HERE = Path(__file__).parent
ROOT = HERE.parent
CACHE = HERE / "csl_cache.json"
UA = {
    "User-Agent": "GIAS-tech-policy-whitepaper/1.0 (mailto:noreply@example.org)",
    "Accept": "application/vnd.citationstyles.csl+json",
}

# citation key -> DOI. Every DOI here was checked against Crossref by
# verify_sources.py (title match) before being added.
DOIS = {
    "farrell2019": "10.1162/isec_a_00351",
    "juhasz2024": "10.1146/annurev-economics-081023-024638",
    "javorcik2004": "10.1257/0002828041464605",
    "borensztein1998": "10.1016/S0022-1996(97)00033-0",
    "alfaro2004": "10.1016/S0022-1996(03)00081-3",
    "ding2024": "10.1093/isq/sqae013",
    "dreher2021": "10.1257/pol.20180631",
    "horn2021": "10.1016/j.jinteco.2021.103539",
    "aiyar2024": "10.1016/j.ejpoleco.2024.102508",
    "freund2024": "10.1016/j.jinteco.2024.104011",
    "malkin2022": "10.1080/09692290.2020.1824930",
    "kennedy2018": "10.1093/ia/iiy044",
    "gilli2019": "10.1162/isec_a_00337",
    "bracken2006": "10.55540/0031-1723.2285",
    "harding2011": "10.1111/j.1468-0297.2011.02454.x",
    "rodriguezclare2001": "10.1080/14649880120067301",
    "paus2008": "10.1007/s12116-007-9016-2",
    "jenkins2012": "10.1080/01436597.2012.691834",
    "brautigam2020": "10.1080/23792949.2019.1689828",
    "heeks2024": "10.1080/01972243.2024.2315875",
    "arnold2024": "10.1080/09692290.2023.2297363",
    "aberg2025": "10.1080/01436597.2025.2546668",
    "westhuizen2024": "10.1590/0034-7329202400216",
    "bown2020": "10.11644/KIEP.EAER.2020.24.4.384",
    "bownwang2024": "10.1257/jep.38.4.81",
    "weiss2021": "10.1080/13563467.2020.1766431",
    "aggarwal2020": "10.1142/S1013251120400068",
    "asiedu2006": "10.1111/j.1467-9701.2006.00758.x",
    "danzman2023": "10.1093/isq/sqad026",
    "fajgelbaum2024": "10.1257/aeri.20230094",
    "luo2023": "10.1057/s41267-023-00620-3",
    "evenett2024": "10.1111/twec.13608",
    "urdinez2016": "10.1111/laps.12000",
    "kalantzakos2020": "10.1080/03932729.2020.1786926",
    "gereffi2021": "10.1057/s42214-021-00102-z",
    "caneswrone2020": "10.1177/1369148120947353",
    "roberts2019": "10.1093/jiel/jgz036",
    "grimes2022": "10.1016/j.telpol.2020.101959",
    "muller2023": "10.1080/10220461.2023.2226108",
    "calabrese2023": "10.1002/jid.3664",
    "gereffi2019": "10.18356/86211a29-en",
    "dreher2022": "10.1017/9781108564496",
    "ding2024book": "10.1515/9780691260372",
}

# Corrections applied on top of the registry record, each for a stated reason.
OVERRIDES = {
    # Registry stores these names in capitals and the journal name with an HTML entity.
    "aggarwal2020": {
        "author": [{"family": "Aggarwal", "given": "Vinod K."}, {"family": "Reddie", "given": "Andrew W."}],
        "container-title": "Issues & Studies",
        "issue": "2",
    },
    # Registry lists the publisher as author; the article's authors are on the paper itself.
    "gereffi2019": {
        "author": [
            {"family": "Gereffi", "given": "Gary"},
            {"family": "Frederick", "given": "Stacey"},
            {"family": "Bamber", "given": "Penny"},
        ]
    },
    # Published online ahead of an issue; no volume assigned in the registry.
    "aberg2025": {"issued": {"date-parts": [[2025]]}, "status": "advance online publication"},
    "westhuizen2024": {"issued": {"date-parts": [[2024]]}},
    "bracken2006": {"issued": {"date-parts": [[2006]]}},
    "ding2024book": {
        "type": "book",
        "title": "Technology and the Rise of Great Powers: How Diffusion Shapes Economic Competition",
        "publisher-place": "Princeton, NJ",
    },
    "dreher2022": {
        "type": "book",
        "title": "Banking on Beijing: The Aims and Impacts of China's Overseas Development Program",
        "publisher-place": "Cambridge",
        "issued": {"date-parts": [[2022]]},
    },
}

KEEP = [
    "type", "title", "author", "editor", "container-title", "volume", "issue", "page",
    "issued", "DOI", "publisher", "publisher-place", "number", "URL", "status",
]


def clean(text):
    text = re.sub(r"<[^>]+>", "", text or "")
    text = text.replace("&amp;", "&")
    return re.sub(r"\s+", " ", text).strip()


def fetch(doi):
    for attempt in range(4):
        r = requests.get(f"https://doi.org/{doi}", headers=UA, timeout=60)
        if r.status_code == 200:
            return r.json()
        time.sleep(2 * (attempt + 1))
    raise RuntimeError(f"DOI {doi} returned {r.status_code}")


def main():
    cache = json.loads(CACHE.read_text(encoding="utf-8")) if CACHE.exists() else {}
    items = []
    for key, doi in DOIS.items():
        if key not in cache:
            cache[key] = fetch(doi)
            CACHE.write_text(json.dumps(cache, indent=1, ensure_ascii=False), encoding="utf-8")
            time.sleep(0.2)
        raw = cache[key]
        item = {k: raw[k] for k in KEEP if k in raw and raw[k] not in (None, "", [])}
        item["id"] = key
        item["title"] = clean(raw.get("title", ""))
        subtitle = raw.get("subtitle")
        if subtitle and isinstance(subtitle, list) and subtitle[0] and subtitle[0] not in item["title"]:
            item["title"] = f"{item['title']}: {clean(subtitle[0])}"
        if "container-title" in item:
            item["container-title"] = clean(item["container-title"])
        # Prefer the print year (the year of the volume) over the online-first date.
        printed = raw.get("published-print") or raw.get("published")
        if printed and printed.get("date-parts"):
            item["issued"] = {"date-parts": [[printed["date-parts"][0][0]]]}
        elif "issued" in item:
            item["issued"] = {"date-parts": [[item["issued"]["date-parts"][0][0]]]}
        item["author"] = [
            {k: a[k] for k in ("family", "given", "literal") if k in a} for a in item.get("author", [])
        ]
        if item["type"] == "journal-article":
            item["type"] = "article-journal"
            item.pop("publisher", None)
        if not item.get("page") and raw.get("article-number"):
            item["page"] = raw["article-number"]
        item.pop("URL", None)  # the DOI is the stable link
        item.update(OVERRIDES.get(key, {}))
        items.append(item)

    manual = json.loads((HERE / "manual_references.json").read_text(encoding="utf-8"))
    ids = {i["id"] for i in items}
    for m in manual:
        if m["id"] in ids:
            raise SystemExit(f"duplicate key {m['id']}")
        items.append(m)

    # Short titles for the notes: the main title without its subtitle. The full title
    # stays in the reference list. Skipped where the main title is under three words.
    for item in items:
        if item.get("title-short"):
            continue
        match = re.match(r"^(.+?)(: |\? )", item.get("title", ""))
        if match:
            short = match.group(1) + ("?" if match.group(2) == "? " else "")
            if len(short.split()) >= 3:
                item["title-short"] = short

    items.sort(key=lambda i: i["id"])
    out = ROOT / "paper" / "references.json"
    out.write_text(json.dumps(items, indent=1, ensure_ascii=False), encoding="utf-8")
    print(f"wrote {out} with {len(items)} entries ({len(DOIS)} from DOI registry, {len(manual)} manual)")
    for i in items:
        if i["id"] in DOIS:
            names = "; ".join(a.get("family", a.get("literal", "?")) for a in i["author"])
            yr = i["issued"]["date-parts"][0][0]
            print(f"  {i['id']}: {names} ({yr}) {i.get('container-title', i.get('publisher', ''))} "
                  f"{i.get('volume', '')}({i.get('issue', '')}): {i.get('page', '')}")


if __name__ == "__main__":
    main()
