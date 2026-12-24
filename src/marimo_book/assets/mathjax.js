// MathJax config expected by pymdownx.arithmatex (generic mode).
//
// CRITICAL: only set window.MathJax if it isn't already defined. Material's
// instant-nav re-executes <body> scripts on every page swap, which means
// this file runs again — and unconditionally assigning
// `window.MathJax = {tex, options}` would overwrite the live library
// (with its typesetPromise / startup / etc.) with a stub config object,
// silently breaking every subsequent re-typeset. The math on the first
// page renders because MathJax completes its initial typeset *before*
// the post-load instant-nav clobber; click any link and the new page's
// arithmatex spans stay as raw `\(...\)` text.
if (!window.MathJax) {
  window.MathJax = {
    tex: {
      inlineMath: [["\\(", "\\)"]],
      displayMath: [["\\[", "\\]"]],
      processEscapes: true,
      processEnvironments: true
    },
    options: {
      ignoreHtmlClass: ".*|",
      processHtmlClass: "arithmatex"
    }
  };
}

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
