# Checks

The scripts behind the checks that the revision notes describe and that `build.py` does not run. Each reads the paper or a built file and prints what it finds. None changes a file. Run them from the repository root.

| Script | What it checks | Needs |
|:--|:--|:--|
| `lint.py` | Prose in `paper/paper.md`: dashes and semicolons, overused words, sentences of more than 42 words, summary numbers the body does not repeat, word count | Python only |
| `a11y.py` | The built website: heading order, names of links and buttons, image alternatives, duplicate ids, text contrast in both themes, keyboard focus, and overflow at five widths | `playwright`, Microsoft Edge |
| `pdflinks.py` | The built PDF: the text alternative on each chart, and where every internal link lands | `pymupdf` |
| `pdfmeta.py` | The built PDF: document properties, and whether each bookmark opens its own heading | `pymupdf` |
| `live_check.py` | The published website against `docs/`, file by file, after a push | `requests` |

```
.venv\Scripts\pip install playwright pymupdf
.venv\Scripts\python checks\lint.py
.venv\Scripts\python checks\a11y.py index.html
.venv\Scripts\python checks\a11y.py sources.html
.venv\Scripts\python checks\pdflinks.py
.venv\Scripts\python checks\pdfmeta.py
.venv\Scripts\python checks\live_check.py
```

The checks that stop a build are in `build.py`: section references, citation keys, figure and table numbers, chart alternatives and date stamps. `build.py links` tests the reference links.
