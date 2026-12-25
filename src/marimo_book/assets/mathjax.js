// Typesets the formulas pymdownx.arithmatex (generic mode) writes.
//
// MathJax keeps its default settings, which read the whole page. Limiting it
// to the `arithmatex` class, as Material's docs do, would leave the formulas
// of headings as raw `\(...\)` in the navigation and the table of contents,
// where Python-Markdown drops the class.

// MathJax 3 adds hidden MathML to each formula for screen readers, and its
// MathML reader takes that for new math on the next run, which nests a copy
// of the formula inside itself (mathjax/MathJax#2892, fixed in MathJax 4).
// The reader's class is changed rather than configured, so a page's own
// window.MathJax still applies.
function skipScreenReaderCopies() {
  const reader = window.MathJax?._?.input?.mathml?.FindMathML?.FindMathML;
  if (!reader) return;
  const processMath = reader.prototype.processMath;
  reader.prototype.processMath = function (found) {
    const written = [...found].filter(
      (math) => this.adaptor.kind(this.adaptor.parent(math)) !== "mjx-assistive-mml"
    );
    return processMath.call(this, new Set(written));
  };
}
skipScreenReaderCopies();

// Belt-and-suspenders typeset boot. The DOMContentLoaded path covers
// direct loads where the MathJax library hasn't quite finished setup by
// the time document$ would normally have emitted; document$.subscribe
// covers Material's instant-nav swaps where DOMContentLoaded does NOT
// re-fire. A direct load can take both paths, on top of the run MathJax
// starts itself, so each run waits on MathJax's own promise for the one
// before it. MathJax pauses a run to load an extension such as
// \boldsymbol's, and a run started in that pause replaces a formula that
// the paused one replaces again when it resumes, which throws "Cannot
// read properties of null (reading 'replaceChild')", and draws the
// extension's commands as red text.
function typesetMath() {
  if (window.MathJax && MathJax.typesetPromise) {
    MathJax.startup.promise = MathJax.startup.promise
      .catch(reportFailedRun) // MathJax's own first run
      .then(() => MathJax.typesetPromise())
      .catch(reportFailedRun);
  }
}
// A failed run must not stop the ones after it. It also leaves its formulas
// in MathJax's list, where the next run would replace each of them twice.
function reportFailedRun(error) {
  console.error("MathJax could not typeset:", error);
  MathJax.typesetClear();
}
if (document.readyState === "loading") {
  document.addEventListener("DOMContentLoaded", typesetMath);
} else {
  typesetMath();
}
if (typeof document$ !== "undefined" && document$.subscribe) {
  document$.subscribe(typesetMath);
}
