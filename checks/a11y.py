"""Accessibility checks on the built site, run in the installed Edge.

    python checks/a11y.py [index.html|sources.html]

Reports: heading order, names of links and buttons, image alternatives, duplicate ids,
text contrast in both themes, what the Tab key reaches and whether focus is visible,
and sideways overflow at desktop, tablet and phone widths.

Run from the repository root after `python build.py site`. Needs the `playwright` package
and Microsoft Edge.
"""
import sys
from pathlib import Path
from playwright.sync_api import sync_playwright

page_name = sys.argv[1] if len(sys.argv) > 1 else "index.html"
URL = (Path("docs") / page_name).resolve().as_uri()

STRUCTURE = """() => {
  const out = {};
  const heads = [...document.querySelectorAll('h1,h2,h3,h4,h5,h6')].filter(h => h.offsetParent !== null);
  out.h1 = heads.filter(h => h.tagName === 'H1').map(h => h.textContent.trim().slice(0, 50));
  out.skips = [];
  let prev = 0;
  for (const h of heads) {
    const lvl = +h.tagName[1];
    if (prev && lvl > prev + 1) out.skips.push(`h${prev} -> h${lvl}: ${h.textContent.trim().slice(0, 50)}`);
    prev = lvl;
  }
  out.headings = heads.length;
  const name = el => (el.getAttribute('aria-label') || el.textContent || el.getAttribute('title') || '').trim();
  out.unnamedLinks = [...document.querySelectorAll('a[href]')].filter(a => !name(a) && !a.querySelector('img[alt]:not([alt=""])')).map(a => a.outerHTML.slice(0, 120));
  out.unnamedButtons = [...document.querySelectorAll('button, summary')].filter(b => !name(b)).map(b => b.outerHTML.slice(0, 120));
  out.imgs = [...document.querySelectorAll('img')].map(i => (i.getAttribute('alt') || 'MISSING').slice(0, 40));
  const ids = {};
  for (const el of document.querySelectorAll('[id]')) ids[el.id] = (ids[el.id] || 0) + 1;
  out.duplicateIds = Object.keys(ids).filter(k => ids[k] > 1);
  out.brokenAnchors = [...document.querySelectorAll('a[href^="#"]')].map(a => a.getAttribute('href')).filter(h => h.length > 1 && !document.getElementById(decodeURIComponent(h.slice(1))));
  out.lang = document.documentElement.lang;
  out.landmarks = ['header', 'nav', 'main', 'aside', 'footer'].map(t => `${t}:${document.querySelectorAll(t).length}`).join(' ');
  out.tablesWithoutHeaders = [...document.querySelectorAll('table')].filter(t => !t.querySelector('th')).length;
  out.tablesWithoutCaption = [...document.querySelectorAll('table')].filter(t => !t.querySelector('caption')).length;
  return out;
}"""

CONTRAST = """() => {
  const parse = c => { const m = c.match(/[\\d.]+(?:e-?\\d+)?/g).map(Number); if (c.startsWith('color(')) return {r: m[0] * 255, g: m[1] * 255, b: m[2] * 255, a: m.length > 3 ? m[3] : 1}; return {r: m[0], g: m[1], b: m[2], a: m.length > 3 ? m[3] : 1}; };
  const lum = ({r, g, b}) => { const f = v => { v /= 255; return v <= 0.03928 ? v / 12.92 : Math.pow((v + 0.055) / 1.055, 2.4); }; return 0.2126 * f(r) + 0.7152 * f(g) + 0.0722 * f(b); };
  const over = (top, under) => ({r: top.r * top.a + under.r * (1 - top.a), g: top.g * top.a + under.g * (1 - top.a), b: top.b * top.a + under.b * (1 - top.a), a: 1});
  const bgOf = el => {
    const layers = [];
    for (let e = el; e; e = e.parentElement) {
      const cs = getComputedStyle(e);
      if (cs.backgroundImage !== 'none') return null;  // gradient: skip
      const c = parse(cs.backgroundColor);
      if (c.a > 0) { layers.push(c); if (c.a === 1) break; }
    }
    let base = {r: 255, g: 255, b: 255, a: 1};
    const root = parse(getComputedStyle(document.documentElement).backgroundColor);
    if (root.a > 0) base = over(root, base);
    for (const l of layers.reverse()) base = over(l, base);
    return base;
  };
  const seen = {};
  const walker = document.createTreeWalker(document.body, NodeFilter.SHOW_TEXT);
  let n;
  while ((n = walker.nextNode())) {
    if (!n.textContent.trim()) continue;
    const el = n.parentElement;
    if (!el || el.closest('[hidden], script, style')) continue;
    const cs = getComputedStyle(el);
    if (cs.visibility === 'hidden' || cs.display === 'none' || el.getClientRects().length === 0) continue;
    const bg = bgOf(el);
    if (!bg) continue;
    const fg = over(parse(cs.color), bg);
    const l1 = lum(fg), l2 = lum(bg);
    const ratio = (Math.max(l1, l2) + 0.05) / (Math.min(l1, l2) + 0.05);
    const px = parseFloat(cs.fontSize), bold = +cs.fontWeight >= 700;
    const large = px >= 24 || (bold && px >= 18.66);
    const need = large ? 3 : 4.5;
    if (ratio < need) {
      const key = `${cs.color} on rgb(${Math.round(bg.r)},${Math.round(bg.g)},${Math.round(bg.b)})`;
      if (!seen[key]) seen[key] = {ratio: ratio.toFixed(2), need, count: 0, sample: `${el.tagName.toLowerCase()}.${el.className}: ${n.textContent.trim().slice(0, 40)}`};
      seen[key].count++;
    }
  }
  return seen;
}"""

FOCUS = """() => {
  const el = document.activeElement;
  if (!el || el === document.body) return null;
  const cs = getComputedStyle(el);
  const r = el.getBoundingClientRect();
  const visible = (cs.outlineStyle !== 'none' && parseFloat(cs.outlineWidth) > 0) || cs.boxShadow !== 'none';
  return {tag: el.tagName.toLowerCase(), cls: el.className, text: (el.getAttribute('aria-label') || el.textContent || '').trim().slice(0, 34),
          indicator: visible, onScreen: r.width > 0 && r.height > 0 && r.bottom > 0 && r.top < innerHeight};
}"""

with sync_playwright() as p:
    browser = p.chromium.launch(channel="msedge")

    page = browser.new_context(viewport={"width": 1280, "height": 800}).new_page()
    page.goto(URL, wait_until="networkidle")
    s = page.evaluate(STRUCTURE)
    print("== structure ==")
    for k, v in s.items():
        print(f"  {k}: {v}")

    print("== contrast (text below the WCAG AA ratio) ==")
    for theme in ("light", "dark"):
        pg = browser.new_context(viewport={"width": 1280, "height": 800}, color_scheme=theme).new_page()
        pg.goto(URL + f"?theme={theme}", wait_until="networkidle")
        bad = pg.evaluate(CONTRAST)
        print(f"  {theme}: {len(bad)} failing colour pairs")
        for key, v in bad.items():
            print(f"    {key}: {v['ratio']} (needs {v['need']}), {v['count']} text runs, e.g. {v['sample']}")
        pg.close()

    print("== keyboard: first 14 Tab stops at desktop width ==")
    page.evaluate("window.scrollTo(0, 0)")
    missing = 0
    for i in range(14):
        page.keyboard.press("Tab")
        page.wait_for_timeout(450)
        f = page.evaluate(FOCUS)
        if f and not f["indicator"]:
            missing += 1
        print("  ", i + 1, f)
    # the skip link: first Tab, then Enter should move to the paper
    page.goto(URL, wait_until="networkidle")
    page.keyboard.press("Tab")
    page.keyboard.press("Enter")
    page.wait_for_timeout(300)
    print("   after the skip link:", page.evaluate("({hash: location.hash, scrolled: scrollY > 100})"))
    # every focusable element in the whole page
    total = page.evaluate("""() => {
      const els = [...document.querySelectorAll('a[href], button, summary, [tabindex]:not([tabindex="-1"])')].filter(e => e.offsetParent !== null);
      let noRing = [];
      for (const e of els) { e.focus({preventScroll: true}); const cs = getComputedStyle(e);
        const ok = (cs.outlineStyle !== 'none' && parseFloat(cs.outlineWidth) > 0) || cs.boxShadow !== 'none';
        if (!ok) noRing.push(e.outerHTML.slice(0, 90)); }
      return {count: els.length, noRing: noRing.slice(0, 8), noRingCount: noRing.length};
    }""")
    print("   focusable elements:", total["count"], "| without a visible focus indicator when focused by script:", total["noRingCount"], total["noRing"][:4])

    print("== widths ==")
    for width, height, mobile in ((1440, 900, False), (1024, 768, False), (820, 1180, False), (390, 844, True), (320, 640, True)):
        ctx = browser.new_context(viewport={"width": width, "height": height}, is_mobile=mobile, has_touch=mobile, device_scale_factor=1)
        pg = ctx.new_page()
        pg.goto(URL, wait_until="networkidle")
        d = pg.evaluate("""() => {
          const cw = document.documentElement.clientWidth; const wide = [];
          for (const el of document.querySelectorAll('body *')) { const r = el.getBoundingClientRect();
            if (r.right > cw + 1 && r.width > 0 && !el.closest('.table-wrap table')) wide.push(el.tagName + '.' + (el.className || el.id)); }
          const small = [...document.querySelectorAll('a.btn, button, summary, .to-top')].filter(e => e.offsetParent !== null && e.tabIndex >= 0).filter(e => { const r = e.getBoundingClientRect(); return r.height < 24 || r.width < 24; }).map(e => e.tagName + ':' + e.textContent.trim().slice(0, 20));
          return {scrollW: document.documentElement.scrollWidth, cw, wide: wide.slice(0, 6), smallTargets: small};
        }""")
        print(f"  {width}px: page {d['scrollW']} vs window {d['cw']}; elements past the edge: {d['wide'] or 'none'}; controls under 24px: {d['smallTargets'] or 'none'}")
        ctx.close()
    browser.close()
