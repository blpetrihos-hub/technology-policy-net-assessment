"""Checks on the built PDF: document properties, and whether each bookmark opens the page
that carries its heading.

    python checks/pdfmeta.py

Run from the repository root after `python build.py pdf`. Needs the `pymupdf` package.
"""
import fitz, re
d = fitz.open("GIAS_Technology_Policy_Net_Assessment.pdf")
print(d.metadata)
print("pages", d.page_count)
for lvl, title, page, dest in d.get_toc(simple=False):
    # find where the heading text actually is
    found = [i + 1 for i in range(d.page_count) if d[i].search_for(title[:40])]
    print(lvl, repr(title[:50]), "toc page", page, "to", dest.get("to"), "text on", found[:4])
kinds = {}
bad = 0
for i, p in enumerate(d):
    for l in p.get_links():
        k = l["kind"]
        kinds[k] = kinds.get(k, 0) + 1
print("link kinds", kinds)
cat = d.pdf_catalog()
print("Lang:", d.xref_get_key(cat, "Lang"), "MarkInfo:", d.xref_get_key(cat, "MarkInfo"), "StructTreeRoot:", d.xref_get_key(cat, "StructTreeRoot"))
print("PageMode:", d.xref_get_key(cat, "PageMode"), "ViewerPreferences:", d.xref_get_key(cat, "ViewerPreferences"))
