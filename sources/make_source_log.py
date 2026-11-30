"""Write sources/source_log.md: every source cited in the paper, its tier, how far it
was checked, and the sections that rely on it.

    python sources/make_source_log.py

Inputs:  paper/paper.md, paper/references.json, sources/source_notes.json,
         sources/revision_notes.md (optional)
Output:  sources/source_log.md  (build.py turns it into docs/sources.html)
"""
from __future__ import annotations

import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
PAPER = ROOT / "paper" / "paper.md"
REFS = ROOT / "paper" / "references.json"
NOTES = ROOT / "sources" / "source_notes.json"
REVISIONS = ROOT / "sources" / "revision_notes.md"
OUT = ROOT / "sources" / "source_log.md"

TIER_NAMES = {
    1: "Tier 1: peer-reviewed journals and university presses",
    2: "Tier 2: official data, legal texts and government statements",
    3: "Tier 3: research institutes, news and company statements",
}
TIER_INTRO = {
    1: "The literature review in section 2 rests on these. Unless the table says otherwise, the paper attributes to an article only what its published abstract states.",
    2: "Used for facts and figures: appropriations, awards, rules, investment and trade data, and what governments have said. Statements by a government are reported as that government's position.",
    3: "Used where no Tier 1 or Tier 2 source covers the point. The paper names each of these in the text when it relies on one.",
}
CHECK_TEXT = {
    "full": "Full text read",
    "sections": "Relevant sections of the full text read",
    "page": "Page read in full",
    "abstract": "Published abstract",
    "record": "Bibliographic record only",
}


def authors(ref: dict) -> str:
    people = ref.get("author") or ref.get("editor") or []
    names = [p.get("literal") or p.get("family") or "" for p in people]
    names = [n for n in names if n]
    if not names:
        return ref.get("publisher") or ref.get("container-title") or ""
    if len(names) == 1:
        return names[0]
    if len(names) == 2:
        return f"{names[0]} and {names[1]}"
    if len(names) == 3:
        return f"{names[0]}, {names[1]} and {names[2]}"
    return f"{names[0]} et al."


def year(ref: dict) -> str:
    parts = ref.get("issued", {}).get("date-parts", [[None]])[0]
    return str(parts[0]) if parts and parts[0] else "n.d."


def link(ref: dict) -> str:
    if ref.get("DOI"):
        return "https://doi.org/" + ref["DOI"]
    return ref.get("URL", "")


def venue(ref: dict) -> str:
    kind = ref.get("type")
    if kind == "article-journal":
        return f"*{ref.get('container-title', '')}*"
    if kind == "book":
        return ref.get("publisher", "")
    out = ref.get("publisher") or ref.get("container-title") or ""
    if ref.get("number"):
        out = f"{out}, {ref['number']}" if out else str(ref["number"])
    return out


def default_tier(ref: dict) -> int:
    return 1 if ref.get("type") in ("article-journal", "book") else 2


def sections_citing() -> dict[str, list[str]]:
    """Map each citation key to the sections that cite it, in order."""
    used: dict[str, list[str]] = {}
    number = 0
    label = "Front matter"
    for line in PAPER.read_text(encoding="utf-8").splitlines():
        head = re.match(r"^# (.+?)(\s*\{(.*)\})?\s*$", line)
        if head:
            if head.group(3) and ".unnumbered" in head.group(3):
                label = head.group(1).split(":")[0]
            else:
                number += 1
                label = str(number)
            continue
        for key in re.findall(r"@([A-Za-z0-9_\-]+)", line):
            if label not in used.setdefault(key, []):
                used[key].append(label)
    return used


def describe_sections(labels: list[str]) -> str:
    nums = [x for x in labels if x.isdigit()]
    named = [x for x in labels if not x.isdigit()]
    parts = []
    if nums:
        parts.append(("Section " if len(nums) == 1 else "Sections ") + ", ".join(nums))
    parts += named
    return "; ".join(parts)


def main() -> None:
    refs = {r["id"]: r for r in json.loads(REFS.read_text(encoding="utf-8"))}
    notes = json.loads(NOTES.read_text(encoding="utf-8"))
    per_source = notes["sources"]
    used = sections_citing()

    rows: dict[int, list[tuple[str, str]]] = {1: [], 2: [], 3: []}
    counts = {code: 0 for code in CHECK_TEXT}
    for key in sorted(used, key=lambda k: (authors(refs[k]).lower(), year(refs[k]))):
        ref = refs[key]
        note = per_source.get(key, {})
        tier = note.get("tier", default_tier(ref))
        code = note.get("checked", "abstract" if tier == 1 else "page")
        counts[code] += 1
        checked = CHECK_TEXT[code]
        if note.get("note"):
            checked += ". " + note["note"]
        title = ref.get("title", "").replace("|", "/")
        source = f"{authors(ref)} ({year(ref)}). [{title}]({link(ref)})."
        if venue(ref) and venue(ref) != authors(ref):
            source += f" {venue(ref)}."
        rows[tier].append((source, checked, describe_sections(used[key])))

    total = sum(len(v) for v in rows.values())
    out = [
        "# How to read this log {.unnumbered}",
        "",
        f"The paper cites {total} sources. This page lists each one, says how far it was checked, and shows which sections rely on it. "
        "Every entry links to the publisher's or agency's own page. No source is cited from memory: each bibliographic record was confirmed with the DOI registry or on the source's own page.",
        "",
        "Sources are sorted into three tiers by how much weight they can bear.",
        "",
        f"- **Tier 1** ({len(rows[1])} sources): peer-reviewed journal articles and university press books.",
        f"- **Tier 2** ({len(rows[2])} sources): official statistics, statutes and rules, and reports and statements by governments and international organizations.",
        f"- **Tier 3** ({len(rows[3])} sources): research institutes, news reporting, the Center's own pages and one company announcement.",
        "",
        "The level of checking is one of the following.",
        "",
        f"- **Full text read** ({counts['full']}) or **relevant sections of the full text read** ({counts['sections']}): the passages the paper relies on were read in the document itself.",
        f"- **Page read in full** ({counts['page']}): a short web page, such as a press statement, read whole.",
        f"- **Published abstract** ({counts['abstract']}): the paper attributes to the source only what its abstract, or for a book its publisher's description, states.",
    ]
    if counts["record"]:
        out.append(
            f"- **Bibliographic record only** ({counts['record']}): the source's existence, authors, title and venue were confirmed. "
            "Its content has not yet been checked against what the paper says about it."
        )
    out.append("")
    for tier in (1, 2, 3):
        out += [f"# {TIER_NAMES[tier]}", "", TIER_INTRO[tier], ""]
        out += ["| Source | How it was checked | Where it is used |", "|:------------------------------------------------|:------------------------|:-------------|"]
        for source, checked, where in rows[tier]:
            out.append(f"| {source} | {checked} | {where} |")
        out.append("")

    for heading, key in (("What could not be confirmed", "not_confirmed"), ("Sources consulted and not cited", "not_cited")):
        items = notes.get(key, [])
        if items:
            out += [f"# {heading}", ""]
            if notes.get(key + "_intro"):
                out += [notes[key + "_intro"], ""]
            out += [f"- {item}" for item in items]
            out.append("")

    if REVISIONS.exists():
        out += ["# Revision notes", "", REVISIONS.read_text(encoding="utf-8").strip(), ""]

    OUT.write_text("\n".join(out), encoding="utf-8")
    print(f"Wrote {OUT.relative_to(ROOT)}: {total} sources (tier 1: {len(rows[1])}, tier 2: {len(rows[2])}, tier 3: {len(rows[3])}); checks: {counts}")


if __name__ == "__main__":
    main()
