"""Checks on the built PDF: the text alternative attached to each chart, and where every
internal link lands (section links, and links from a note to the reference list).

    python checks/pdflinks.py

Run from the repository root after `python build.py pdf`. Needs the `pymupdf` package.
"""
import pymupdf, re
d = pymupdf.open("GIAS_Technology_Policy_Net_Assessment.pdf")
# 1. alt text in content streams
alts = 0
for i, p in enumerate(d):
    for x in p.get_contents():
        s = d.xref_stream(x)
        for m in re.finditer(rb"/Span\s*<<\s*/Alt\s*(<[0-9A-Fa-f]+>|\([^)]*\))", s):
            alts += 1
            raw = m.group(1)
            if raw.startswith(b"<"):
                txt = bytes.fromhex(raw[1:-1].decode()).decode("utf-16", "replace")
            else:
                txt = raw.decode("latin-1")
            print("page", i + 1, "Alt:", txt[:90])
print("alt spans:", alts)
# 2. internal links: where does each named destination land?
toc = {t: (pg, dest.get("to")) for _, t, pg, dest in d.get_toc(simple=False)}
names = d.resolve_names()
by_name = {}
unresolved = 0
for i, p in enumerate(d):
    for l in p.get_links():
        if l["kind"] != pymupdf.LINK_NAMED:
            continue
        name = l.get("nameddest") or l.get("name")
        tgt = names.get(name)
        if not tgt:
            unresolved += 1
            continue
        by_name.setdefault(name, []).append((i + 1, tgt["page"] + 1))
print("unresolved internal links:", unresolved, "distinct targets:", len(by_name))
for name, uses in sorted(by_name.items()):
    if not name.startswith(("ref-", "cite", "Hfootnote", "footnote")):
        print(f"  {name}: lands on page {uses[0][1]} (used {len(uses)}x, e.g. from page {uses[0][0]})")
refs = [u for n, us in by_name.items() if n.startswith("ref-") for u in us]
print("citation links:", len(refs), "landing pages:", sorted({b for a, b in refs}))
