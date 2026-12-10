"""Prose checks on paper/paper.md: dashes and semicolons, a list of overused words, sentences
of more than 42 words, numbers in the executive summary that the body does not repeat, and
the word count.

    python checks/lint.py

Run from the repository root. Needs nothing beyond Python.
"""
import re
t = open("paper/paper.md", encoding="utf-8").read()
body = t.split("# References", 1)[0]
print("em dashes:", body.count("\u2014"), "| spaced hyphens:", len(re.findall(r" - ", body)), "| semicolons in prose lines:", sum(l.count(";") for l in body.splitlines() if not l.startswith("|") and "[@" not in l and "label" not in l))
words = ["very", "crucial", "key role", "landscape", "robust", "leverage", "moreover", "furthermore", "in order to", "it is important", "notably", "significant", "pivotal", "underscore", "utilize", "navigate", "foster", "delve", "rather than", "not only", "whether or not", "in terms of"]
for w in words:
    n = len(re.findall(r"\b" + w + r"\b", body, re.I))
    if n: print(f"  {w}: {n}")
# long sentences
prose = re.sub(r"\[@[^\]]+\]", "", body)
prose = "\n".join(l for l in prose.splitlines() if l and not l.startswith(("|", "#", "!", ":::", "Table:", "---")))
sents = re.split(r"(?<=[.?!])\s+", prose)
long = [s for s in sents if len(s.split()) > 42]
print("sentences:", len(sents), "over 42 words:", len(long))
for s in long: print("  -", len(s.split()), s[:160])
# summary numbers present in body
summ, rest = body.split("# Introduction and method", 1)
nums = set(re.findall(r"\\?\$?\d[\d,.]*\d(?: (?:percent|billion|million|trillion))?|\b\d+ (?:percent|countries|projects)", summ))
miss = [n for n in sorted(nums) if n.replace("\\", "") not in rest.replace("\\", "")]
print("summary numbers not found verbatim in body:", miss)
print("words:", len(re.findall(r"[A-Za-z0-9][A-Za-z0-9'\-]*", re.sub(r"\[@[^\]]+\]", "", body))))
