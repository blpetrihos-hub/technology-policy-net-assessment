// Small, dependency-free behaviours for the paper site:
// theme toggle, reading progress, contents highlighting, footnote pop-ups.
(function () {
  "use strict";
  var root = document.documentElement;

  // ---- Theme toggle (remembers the reader's choice) ----
  var toggle = document.getElementById("theme-toggle");
  function currentTheme() {
    if (root.dataset.theme) return root.dataset.theme;
    return window.matchMedia("(prefers-color-scheme: dark)").matches ? "dark" : "light";
  }
  if (toggle) {
    toggle.addEventListener("click", function () {
      var next = currentTheme() === "dark" ? "light" : "dark";
      root.dataset.theme = next;
      try { localStorage.setItem("theme", next); } catch (e) {}
    });
  }

  // ---- Contents: collapse on small screens ----
  var tocBox = document.getElementById("toc-box");
  var narrow = window.matchMedia("(max-width: 980px)");
  // On a wide screen the list is always open, so its heading is not a control and is
  // taken out of the Tab order. On a narrow one it opens and closes the list.
  function syncToc() {
    if (!tocBox) return;
    tocBox.open = !narrow.matches;
    var s = tocBox.querySelector("summary");
    if (s) s.tabIndex = narrow.matches ? 0 : -1;
  }
  syncToc();
  if (narrow.addEventListener) narrow.addEventListener("change", syncToc);
  if (tocBox) {
    tocBox.addEventListener("click", function (e) {
      if (narrow.matches && e.target.closest("a")) tocBox.open = false;
    });
    var summary = tocBox.querySelector("summary");
    if (summary) summary.addEventListener("click", function (e) { if (!narrow.matches) e.preventDefault(); });
  }

  // ---- Reading progress and back-to-top ----
  var bar = document.getElementById("progress-bar");
  var toTop = document.getElementById("to-top");
  var ticking = false;
  function onScroll() {
    if (ticking) return;
    ticking = true;
    requestAnimationFrame(function () {
      var max = document.documentElement.scrollHeight - window.innerHeight;
      var pct = max > 0 ? Math.min(100, (window.scrollY / max) * 100) : 0;
      if (bar) bar.style.width = pct + "%";
      if (toTop) toTop.classList.toggle("show", window.scrollY > 900);
      ticking = false;
    });
  }
  window.addEventListener("scroll", onScroll, { passive: true });
  onScroll();

  // ---- Contents highlighting ----
  var tocLinks = Array.prototype.slice.call(document.querySelectorAll("#toc a[href^='#']"));
  var targets = tocLinks
    .map(function (a) { return document.getElementById(decodeURIComponent(a.getAttribute("href").slice(1))); })
    .filter(Boolean);
  function setActive(id) {
    tocLinks.forEach(function (a) {
      var on = a.getAttribute("href") === "#" + id;
      a.classList.toggle("active", on);
      if (on) {
        document.querySelectorAll("#toc li.open").forEach(function (li) { li.classList.remove("open"); });
        var li = a.closest("#toc > ul > li");
        if (li) li.classList.add("open");
      }
    });
  }
  function updateActive() {
    var line = 120;
    var current = null;
    for (var i = 0; i < targets.length; i++) {
      var heading = targets[i].querySelector("h2, h3") || targets[i];
      if (heading.getBoundingClientRect().top <= line) current = targets[i].id; else break;
    }
    if (current) setActive(current);
  }
  if (targets.length) {
    window.addEventListener("scroll", function () { requestAnimationFrame(updateActive); }, { passive: true });
    updateActive();
  }

  // ---- Footnote pop-ups ----
  // With a mouse or a keyboard the note shows while its number is pointed at or focused, and a
  // click goes to the note in the list. On a touch screen a tap used to do only that, and threw
  // the reader to the end of the page. A tap now opens the note in place, as a small dialog
  // with a link to the note in the list and a Close button. It stays open until the reader
  // closes it or taps elsewhere.
  var pop = document.getElementById("note-pop");
  var hideTimer = null;
  var pinned = null;      // the note number whose pop-up was opened by a tap
  var quiet = false;      // true while focus is handed back to a note number
  var lastPointer = "";
  var downAt = null;
  function place(ref) {
    var r = ref.getBoundingClientRect();
    var top = window.scrollY + r.bottom + 8;
    var left = window.scrollX + r.left - 20;
    var width = pop.offsetWidth;
    left = Math.max(window.scrollX + 12, Math.min(left, window.scrollX + document.documentElement.clientWidth - width - 12));
    if (r.bottom + pop.offsetHeight + 16 > window.innerHeight && r.top - pop.offsetHeight - 8 > 0) top = window.scrollY + r.top - pop.offsetHeight - 8;
    pop.style.top = top + "px";
    pop.style.left = left + "px";
  }
  function showNote(ref) {
    var note = document.getElementById(ref.getAttribute("href").slice(1));
    if (!note || !pop) return;
    clearTimeout(hideTimer);
    pop.innerHTML = note.innerHTML;
    pop.hidden = false;
    place(ref);
  }
  function pinNote(ref) {
    var id = ref.getAttribute("href").slice(1);
    var note = document.getElementById(id);
    if (!note || !pop) return false;
    clearTimeout(hideTimer);
    var number = id.replace(/^fn/, "");
    pop.innerHTML = note.innerHTML;
    var more = document.createElement("p");
    more.className = "note-pop-more";
    var link = document.createElement("a");
    link.href = "#" + id;
    link.textContent = "Note " + number + " in the list";
    var close = document.createElement("button");
    close.type = "button";
    close.className = "note-pop-close";
    close.textContent = "Close";
    close.addEventListener("click", function () { closeNote(true); });
    more.appendChild(link);
    more.appendChild(close);
    pop.appendChild(more);
    pop.setAttribute("role", "dialog");
    pop.setAttribute("aria-label", "Note " + number);
    pop.tabIndex = -1;
    pop.hidden = false;
    place(ref);
    pinned = ref;
    pop.focus({ preventScroll: true }); // so that a screen reader reads the note
    return true;
  }
  function closeNote(giveFocusBack) {
    clearTimeout(hideTimer);
    var ref = pinned;
    pinned = null;
    if (!pop) return;
    pop.hidden = true;
    pop.setAttribute("role", "tooltip");
    pop.removeAttribute("aria-label");
    pop.removeAttribute("tabindex");
    if (giveFocusBack && ref) {
      quiet = true;
      ref.focus({ preventScroll: true });
      quiet = false;
    }
  }
  function hideNote() {
    if (pinned) return;
    hideTimer = setTimeout(function () { if (pop && !pinned) pop.hidden = true; }, 160);
  }
  var canHover = window.matchMedia("(hover: hover)").matches;
  document.addEventListener("pointerdown", function (e) {
    lastPointer = e.pointerType || "";
    downAt = { x: e.clientX, y: e.clientY };
  }, true);
  document.querySelectorAll("a.footnote-ref").forEach(function (ref) {
    if (canHover) {
      ref.addEventListener("mouseenter", function () { if (!pinned) showNote(ref); });
      ref.addEventListener("mouseleave", hideNote);
    }
    ref.addEventListener("focus", function () { if (!pinned && !quiet) showNote(ref); });
    ref.addEventListener("blur", hideNote);
    ref.addEventListener("click", function (e) {
      // A keyboard "click" (Enter) has no pointer behind it and keeps its usual meaning.
      var touch = e.detail !== 0 && (lastPointer === "touch" || lastPointer === "pen" || (!canHover && lastPointer !== "mouse"));
      if (!touch || !pop) return;
      if (pinned === ref) { e.preventDefault(); closeNote(true); return; }
      if (pinNote(ref)) e.preventDefault();
    });
  });
  if (pop) {
    pop.addEventListener("mouseenter", function () { clearTimeout(hideTimer); });
    pop.addEventListener("mouseleave", hideNote);
    // A link inside the dialog goes where it says, and the dialog closes behind it.
    pop.addEventListener("click", function (e) { if (pinned && e.target.closest("a")) setTimeout(closeNote, 0); });
  }
  // A tap elsewhere closes the dialog. A swipe to scroll does not: it ends without a pointerup,
  // or ends away from where it began.
  document.addEventListener("pointerup", function (e) {
    if (!pinned || !downAt || e.target.closest("#note-pop") || e.target.closest("a.footnote-ref")) return;
    if (Math.abs(e.clientX - downAt.x) < 10 && Math.abs(e.clientY - downAt.y) < 10) closeNote(false);
  });
  document.addEventListener("keydown", function (e) {
    if (e.key !== "Escape") return;
    if (pinned) closeNote(true); else if (pop) pop.hidden = true;
  });
})();
