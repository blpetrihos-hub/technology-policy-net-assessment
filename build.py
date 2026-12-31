"""Build the white paper PDF and the website from one source file.

    python build.py          # build both
    python build.py pdf      # only the PDF
    python build.py site     # only the website
    python build.py links    # request every cited reference and report any that fail

Inputs
    paper/paper.md                  the paper (the single source of truth)
    paper/references.json           bibliography (built by sources/build_bibliography.py)
    paper/preamble.tex, filters.lua page design and pandoc filter
    figures/*.png, *.svg            charts (built by figures/make_figures.py)
    site/template.html, style.css, site.js, card.png (drawn by site/make_card.py)
    sources/source_log.md           source log (built by sources/make_source_log.py)

Outputs
    GIAS_Technology_Policy_Net_Assessment.pdf   (workspace root, copied into docs/)
    docs/                                        the GitHub Pages site
"""
from __future__ import annotations

import concurrent.futures
import hashlib
import json
import os
import re
import shutil
import subprocess
import sys
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent
PAPER = ROOT / "paper" / "paper.md"
REFS = ROOT / "paper" / "references.json"
CSL = ROOT / "paper" / "chicago-shortened-notes-bibliography.csl"
FILTER = ROOT / "paper" / "filters.lua"
PREAMBLE = ROOT / "paper" / "preamble.tex"
SITE = ROOT / "site"
DOCS = ROOT / "docs"
BUILD = ROOT / "build"
SOURCE_LOG = ROOT / "sources" / "source_log.md"

PDF_NAME = "GIAS_Technology_Policy_Net_Assessment.pdf"
REPO_URL = "https://github.com/blpetrihos-hub/technology-policy-net-assessment"
SITE_URL = "https://blpetrihos-hub.github.io/technology-policy-net-assessment/"
SHORT_TITLE = "A Net Assessment of the United States and China, 2000–2026"
DESCRIPTION = (
    "A net assessment of US and Chinese technology policy since 2000, covering the CHIPS and "
    "Science Act, its international fund, foreign direct investment, and the balance in Africa "
    "and Latin America. White paper."
)

MIKTEX = Path(os.environ.get("LOCALAPPDATA", "")) / "Programs" / "MiKTeX" / "miktex" / "bin" / "x64"


def find_pandoc() -> str:
    bundled = ROOT / ".venv" / "Lib" / "site-packages" / "pypandoc" / "files" / "pandoc.exe"
    if bundled.exists():
        return str(bundled)
    found = shutil.which("pandoc")
    if not found:
        sys.exit("pandoc not found. Install it, or run: pip install pypandoc_binary")
    return found


def run(cmd: list[str]) -> None:
    env = dict(os.environ)
    if MIKTEX.exists():
        env["PATH"] = str(MIKTEX) + os.pathsep + env["PATH"]
    result = subprocess.run(cmd, cwd=ROOT, env=env, capture_output=True, text=True, encoding="utf-8", errors="replace")
    if result.stdout.strip():
        print(result.stdout.strip())
    if result.stderr.strip():
        print(result.stderr.strip())
    if result.returncode != 0:
        sys.exit(f"Command failed ({result.returncode}): {' '.join(cmd[:3])} ...")


def common_args() -> list[str]:
    return [
        "--from", "markdown+smart",
        "--citeproc",
        "--bibliography", str(REFS),
        "--csl", str(CSL),
        "--lua-filter", str(FILTER),
        "--metadata", "link-citations=true",
        "--resource-path", str(ROOT),
    ]


def build_pdf() -> Path:
    out = ROOT / PDF_NAME
    cmd = [
        find_pandoc(), str(PAPER), "-o", str(out),
        *common_args(),
        "--pdf-engine", "xelatex",
        "--number-sections",
        "--toc", "--toc-depth=1",
        "-H", str(PREAMBLE),
        "-V", "documentclass=article",
        "-V", "fontsize=11pt",
        "-V", "papersize=letter",
        "-V", "geometry:margin=1in",
        "-V", "geometry:footskip=0.5in",
        "-V", "mainfont=Palatino Linotype",
        "-V", "sansfont=Segoe UI",
        "-V", "monofont=Consolas",
        "-V", "colorlinks=true",
        "-V", "linkcolor=navy",
        "-V", "urlcolor=navy",
        "-V", "citecolor=navy",
        "-V", "toccolor=ink",
    ]
    run(cmd)
    print(f"PDF  -> {out.relative_to(ROOT)}  ({out.stat().st_size / 1024:.0f} KB)")
    return out


def slug(heading: str) -> str:
    """The id pandoc gives a heading: lower case, punctuation dropped, spaces to hyphens."""
    text = re.sub(r"[^\w\s\-.]", "", heading.lower())
    return re.sub(r"\s+", "-", text.strip())


def check_paper() -> None:
    """Stop the build if a cross-reference or citation in the paper is wrong.

    Section references must be written as links, such as [section 4](#the-chips-and-science-act),
    so that the number can be checked against the order of the headings.
    """
    text = PAPER.read_text(encoding="utf-8")
    problems: list[str] = []

    numbers: dict[str, int] = {}
    count = 0
    for match in re.finditer(r"(?m)^# (.+?)(?:\s*\{(.*)\})?\s*$", text):
        if match.group(2) and ".unnumbered" in match.group(2):
            continue
        count += 1
        numbers[slug(match.group(1))] = count
    for match in re.finditer(r"\[(?:[Ss]ections? )?(\d+)\]\(#([\w\-.]+)\)", text):
        number, target = int(match.group(1)), match.group(2)
        if numbers.get(target) != number:
            problems.append(f"'{match.group(0)}' points to section {numbers.get(target, 'that does not exist')}")
    unlinked = re.sub(r"\[(?:[Ss]ections? )?\d+\]\(#[\w\-.]+\)", "", text)
    # Lower case only: "Section 232" with a capital is a statute, not a part of this paper.
    for match in re.finditer(r"\bsections? \d+", unlinked):
        problems.append(f"'{match.group(0)}' is not written as a link, so its number cannot be checked")

    refs = {r["id"] for r in json.loads(REFS.read_text(encoding="utf-8"))}
    for key in sorted(set(re.findall(r"@([A-Za-z0-9_\-]+)", text)) - refs):
        problems.append(f"citation @{key} has no entry in paper/references.json")

    for label in ("Figure", "Table"):
        captions = [int(n) for n in re.findall(rf"(?m)^(?:!\[|Table: ){label} (\d+)\.", text)]
        if captions != list(range(1, len(captions) + 1)):
            problems.append(f"{label} captions are numbered {captions}")
        prose = re.sub(r"(?m)^!\[.*$", "", text)  # a caption may name a figure in its source
        for n in sorted({int(n) for n in re.findall(rf"{label} (\d+)", prose)} - set(captions)):
            problems.append(f"the text mentions {label} {n}, which has no caption")

    for line in re.findall(r"(?m)^!\[.*$", text):
        if not re.search(r'alt="[^"]{40,}"', line):
            problems.append(f"a chart has no text alternative (alt=\"...\"): {line[:60]}")

    if problems:
        sys.exit("paper/paper.md failed its checks:\n  - " + "\n  - ".join(problems))
    print(f"Checks passed: {count} numbered sections, cross-references, citations, figure and table numbers, chart text")


BROWSER_AGENT = (
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) "
    "Chrome/130.0 Safari/537.36"
)


def fetch_status(url: str) -> int | str:
    """The HTTP status of a page, or the name of the error if it could not be reached."""
    request = urllib.request.Request(url, headers={"User-Agent": BROWSER_AGENT, "Accept": "*/*"})
    for attempt in range(2):
        try:
            with urllib.request.urlopen(request, timeout=45) as response:
                return response.status
        except urllib.error.HTTPError as error:
            return error.code
        except Exception as error:  # timeouts, DNS, TLS
            problem = type(error).__name__
    return problem


def browser_statuses(urls: list[str]) -> dict[str, int | str]:
    """Open pages in a real browser. Some publishers and agencies refuse scripts."""
    try:
        from playwright.sync_api import sync_playwright
    except ImportError:
        return {}
    found: dict[str, int | str] = {}
    with sync_playwright() as play:
        browser = play.chromium.launch(channel="msedge", headless=False)
        context = browser.new_context()
        for url in urls:
            page = context.new_page()
            try:
                response = page.goto(url, wait_until="domcontentloaded", timeout=60000)
                found[url] = response.status if response else "no response"
            except Exception as error:
                found[url] = type(error).__name__
            page.close()
        browser.close()
    return found


def check_links() -> None:
    """Request every reference the paper cites and stop if one cannot be reached.

    A DOI is looked up in the DOI registry, which says whether it exists without asking the
    publisher. Other addresses are requested directly. Those that do not open for a script are
    opened in a browser when Playwright is installed, and listed as unconfirmed otherwise.
    """
    text = PAPER.read_text(encoding="utf-8")
    cited = set(re.findall(r"@([A-Za-z0-9_\-]+)", text))
    refs = [r for r in json.loads(REFS.read_text(encoding="utf-8")) if r["id"] in cited]

    def first_look(ref: dict) -> tuple[str, str, int | str]:
        if ref.get("DOI"):
            address = "https://doi.org/api/handles/" + urllib.parse.quote(ref["DOI"])
            try:
                with urllib.request.urlopen(address, timeout=45) as response:
                    found = json.load(response).get("responseCode") == 1
            except Exception:
                found = False
            return ref["id"], "https://doi.org/" + ref["DOI"], 200 if found else "DOI not registered"
        if not ref.get("URL"):
            return ref["id"], "", "no link"
        return ref["id"], ref["URL"], fetch_status(ref["URL"])

    with concurrent.futures.ThreadPoolExecutor(8) as pool:
        results = list(pool.map(first_look, refs))

    # A script can be refused (401, 403, 429) or fail on a certificate that a browser accepts,
    # so anything that did not open gets a second look in a browser. A missing DOI does not.
    retry = [url for _, url, status in results if status != 200 and url and not str(status).startswith("DOI")]
    second = browser_statuses(retry) if retry else {}
    failed, unconfirmed, by_browser = [], [], 0
    for key, url, status in results:
        if status == 200:
            continue
        if url in retry and url not in second:
            unconfirmed.append(f"@{key}: {status} from a script; open by hand: {url}")
        elif second.get(url) == 200:
            by_browser += 1
        else:
            failed.append(f"@{key}: {second.get(url, status)}  {url}")

    opened = len(results) - len(failed) - len(unconfirmed)
    print(f"Links: {opened} of {len(results)} cited references opened"
          + (f" ({by_browser} of them only in a browser)" if by_browser else ""))
    if unconfirmed:
        print("Not confirmed (install Playwright to test these):\n  - " + "\n  - ".join(unconfirmed))
    if failed:
        sys.exit("Reference links failed:\n  - " + "\n  - ".join(failed))


A_DATE = r"(?:January|February|March|April|May|June|July|August|September|October|November|December) \d{1,2}, \d{4}"


def paper_cutoff() -> str:
    """The date the paper says its information runs to. It is stated twice, in section 1 and in the limitations."""
    match = re.search(rf"information available on ({A_DATE})", PAPER.read_text(encoding="utf-8"))
    return match.group(1) if match else ""


def check_no_stamps() -> None:
    """Stop the build if a publication date comes back.

    The paper and the site carry no date of publication or of building. The one date that stays
    is the cutoff for the paper's information, in the two sentences that state it. Dates of
    events, and the dates on which undated web pages in the reference list were read, are content.
    """
    problems: list[str] = []
    text = PAPER.read_text(encoding="utf-8")
    if re.search(r"(?m)^date:", text.split("---", 2)[1]):
        problems.append("paper/paper.md has a date in its front matter")
    template = (SITE / "template.html").read_text(encoding="utf-8")
    for variable in ("$date$", "$build_date$"):
        if variable in template:
            problems.append(f"site/template.html uses {variable}")
    if re.search(r'get\("date"\)', FILTER.read_text(encoding="utf-8")):
        problems.append("paper/filters.lua puts the date in the PDF's title block")
    notes = ROOT / "sources" / "revision_notes.md"
    if notes.exists():
        for heading in re.findall(rf"(?m)^\*\*Pass \d+:[^*]*{A_DATE}[^*]*\*\*", notes.read_text(encoding="utf-8")):
            problems.append(f"a revision note is dated: {heading}")

    cutoff = paper_cutoff()
    if not cutoff:
        problems.append("the paper does not state the date its information runs to")
    elif text.count(cutoff) != 2:
        problems.append(f"the cutoff date {cutoff} appears {text.count(cutoff)} times in the paper, not in its two sentences only")
    if cutoff and SOURCE_LOG.exists() and cutoff in SOURCE_LOG.read_text(encoding="utf-8"):
        problems.append(f"the source log repeats the cutoff date {cutoff}")
    if problems:
        sys.exit("A date stamp has come back:\n  - " + "\n  - ".join(problems))


def check_built_pages() -> None:
    """After the site is built: no date above or below the paper, and the cutoff only where the paper states it."""
    problems: list[str] = []
    cutoff = paper_cutoff()
    for name, expected in (("index.html", 2), ("sources.html", 0)):
        page = DOCS / name
        if not page.exists():
            continue
        html = page.read_text(encoding="utf-8")
        frame = html.split('<main id="main"', 1)[0] + html.split("</main>", 1)[-1]  # head, top bar, title block, footer
        for found in sorted(set(re.findall(A_DATE, frame))):
            problems.append(f"docs/{name} shows {found} outside the paper's text")
        if cutoff and html.count(cutoff) != expected:
            problems.append(f"docs/{name} shows the cutoff date {html.count(cutoff)} times, expected {expected}")
    if problems:
        sys.exit("A date stamp has come back:\n  - " + "\n  - ".join(problems))
    print("No date stamps: the cutoff date appears only in the paper's two sentences")


def paper_stats() -> dict[str, str]:
    text = PAPER.read_text(encoding="utf-8")
    body = text.split("# References", 1)[0]
    words = len(re.findall(r"[A-Za-z0-9][A-Za-z0-9’'\-]*", re.sub(r"\[@[^\]]+\]", "", body)))
    cited = set(re.findall(r"@([A-Za-z0-9_\-]+)", text))
    refs = {r["id"]: r for r in json.loads(REFS.read_text(encoding="utf-8"))}
    scholarly = sum(1 for k in cited if refs.get(k, {}).get("type") in ("article-journal", "book"))
    return {
        "reading_time": str(round(words / 230)),
        "source_count": str(len(cited & refs.keys())),
        "peer_count": str(scholarly),
    }


def asset_version() -> str:
    digest = hashlib.sha1()
    for name in ("style.css", "site.js"):
        digest.update((SITE / name).read_bytes())
    return digest.hexdigest()[:8]


def html_args(page: str, extra: dict[str, str]) -> list[str]:
    variables = {
        **({"shorttitle": SHORT_TITLE} if page == "paper" else {}),
        "description": DESCRIPTION,
        "site_url": SITE_URL,
        "page_url": SITE_URL + ("" if page == "paper" else f"{page}.html"),
        "card_url": SITE_URL + "assets/card.png",
        "repo_url": REPO_URL,
        "pdf_file": PDF_NAME,
        "asset_version": asset_version(),
        "pageclass": page,
        f"is_{page}": "true",
        **extra,
    }
    # The page title is the only h1, so the paper's sections become h2 and its subsections h3.
    args = ["--to", "html5", "--template", str(SITE / "template.html"), "--section-divs", "--wrap=none",
            "--shift-heading-level-by=1"]
    for key, value in variables.items():
        args += ["-V", f"{key}={value}"]
    return args


def add_notes_heading(html: str) -> str:
    """Give the footnote list a heading and an entry in the contents."""
    if 'id="footnotes"' not in html:
        return html
    html = re.sub(
        r'(<section id="footnotes"[^>]*>)\s*<hr\s*/?>',
        r'\1\n<h2 id="notes-heading">Notes</h2>',
        html,
        count=1,
    )
    toc_start = html.find('<nav id="toc"')
    toc_end = html.find("</nav>", toc_start)
    last_ul = html.rfind("</ul>", toc_start, toc_end)
    if last_ul != -1:
        html = html[:last_ul] + '<li><a href="#footnotes">Notes</a></li>\n' + html[last_ul:]
    return html


def sources_meta() -> list[str]:
    """Title-block fields for the sources page; the status and the author's name come from the paper."""
    front = PAPER.read_text(encoding="utf-8").split("---", 2)[1]
    out = [
        "-V", "title=Sources and checks",
        "-V", "pagetitle=Sources and checks",
        "-V", "subtitle=Every source behind Technology Policy as Statecraft: what kind of source it is, how far it was checked, and where the paper relies on it.",
        "-V", "shorttitle=Technology Policy as Statecraft",
    ]
    for key in ("status", "authorname"):
        match = re.search(rf'(?m)^{key}:\s*"(.*)"\s*$', front)
        if match:
            out += ["-V", f"{key}={match.group(1)}"]
    return out


def build_site(pdf: Path | None) -> None:
    DOCS.mkdir(exist_ok=True)
    (DOCS / "assets").mkdir(exist_ok=True)
    (DOCS / "figures").mkdir(exist_ok=True)
    (DOCS / ".nojekyll").write_text("", encoding="utf-8")
    for name in ("style.css", "site.js", "card.png"):  # card.png: the picture shown when the link is shared
        shutil.copy2(SITE / name, DOCS / "assets" / name)
    for old in (DOCS / "figures").glob("*"):
        old.unlink()
    for svg in sorted((ROOT / "figures").glob("fig*.svg")):
        shutil.copy2(svg, DOCS / "figures" / svg.name)
    pdf = pdf or (ROOT / PDF_NAME)
    if pdf.exists():
        shutil.copy2(pdf, DOCS / PDF_NAME)

    pandoc = find_pandoc()
    index = DOCS / "index.html"
    run([
        pandoc, str(PAPER), "-o", str(index),
        *common_args(),
        *html_args("paper", paper_stats()),
        "--number-sections", "--toc", "--toc-depth=3",
    ])
    index.write_text(add_notes_heading(index.read_text(encoding="utf-8")), encoding="utf-8")
    print(f"Site -> {index.relative_to(ROOT)}")

    if SOURCE_LOG.exists():
        sources = DOCS / "sources.html"
        run([
            pandoc, str(SOURCE_LOG), "-o", str(sources),
            "--from", "markdown+smart",
            "--lua-filter", str(FILTER),
            *html_args("sources", {}),
            *sources_meta(),
            "--toc", "--toc-depth=2",
        ])
        print(f"Site -> {sources.relative_to(ROOT)}")
    else:
        print("Note: sources/source_log.md not found; sources.html was not built.")


def main() -> None:
    target = sys.argv[1] if len(sys.argv) > 1 else "all"
    BUILD.mkdir(exist_ok=True)
    check_paper()
    check_no_stamps()
    if target == "links":
        check_links()
        return
    pdf = None
    if target in ("all", "pdf"):
        pdf = build_pdf()
    if target in ("all", "site"):
        build_site(pdf)
        check_built_pages()


if __name__ == "__main__":
    main()
