# Technology Policy as Statecraft

A net assessment of US and Chinese technology policy from 2000 to 2026, with a focus on foreign direct investment, the CHIPS and Science Act and its international fund, and the balance in Africa and Latin America.

- **Read it online:** <https://blpetrihos-hub.github.io/technology-policy-net-assessment/>
- **PDF:** [GIAS_Technology_Policy_Net_Assessment.pdf](GIAS_Technology_Policy_Net_Assessment.pdf)
- **Sources and how each was checked:** <https://blpetrihos-hub.github.io/technology-policy-net-assessment/sources.html>

> This is an independent discussion draft. It has not been reviewed, published or endorsed by the Gates Global Policy Center or William & Mary.

## How it is put together

The paper is written once, in `paper/paper.md`. The PDF and the website are both built from that file, so they always say the same thing.

| Path | What it holds |
|:--|:--|
| `paper/paper.md` | The paper |
| `paper/references.json` | The bibliography, in CSL JSON |
| `paper/preamble.tex`, `paper/filters.lua` | Page design for the PDF and a small pandoc filter |
| `figures/` | The four charts and the script that draws them from official data |
| `site/` | The website's template, styles and script, and the picture shown when the link is shared |
| `sources/` | The bibliography builder, the source log and the notes behind it |
| `sources/primary/` | Copies of the US government documents behind the paper's figures on the ITSI Fund and Pax Silica |
| `docs/` | The built website, served by GitHub Pages |
| `build.py` | Builds the PDF and the website |
| `checks/` | Scripts for the prose, accessibility, PDF and live-site checks described in the revision notes |

## Sources

Every reference was confirmed with the DOI registry or on the source's own page; none is cited from memory. Sources are sorted into three tiers: peer-reviewed research, official data and legal texts, and research institutes and news. The [source log](sources/source_log.md) lists each source, its tier, how far it was checked and where the paper relies on it. It also lists what could not be confirmed. The build stops if a section reference, a citation or a figure or table number in the paper does not match, and the source log ends with a note on what each of the six review passes changed. `build.py links` opens every cited link and reports any that fail. The paper and the site carry no publication date, and the build stops if one comes back. The one date that stays is the cutoff for the paper's information, which the paper states twice.

## Building it

Requirements: Python 3.10 or later, and a LaTeX distribution with XeLaTeX (MiKTeX or TeX Live). The PDF uses the Palatino Linotype and Segoe UI fonts that ship with Windows.

```
python -m venv .venv
.venv\Scripts\pip install -r requirements.txt
.venv\Scripts\python sources\build_bibliography.py
.venv\Scripts\python figures\make_figures.py
.venv\Scripts\python sources\make_source_log.py
.venv\Scripts\python site\make_card.py
.venv\Scripts\python build.py
```

`build.py pdf` builds only the PDF and `build.py site` only the website. `build.py links` tests the links in the bibliography. It needs the `playwright` package and Microsoft Edge, because many publishers refuse a script and have to be opened in a browser.

The website sets no cookies, uses no trackers and loads nothing from other servers.
