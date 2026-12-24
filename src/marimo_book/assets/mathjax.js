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
// starts itself. A repeated run is harmless, but only once the one before
// it has finished: MathJax pauses a run to load an extension such as
// \boldsymbol's, and a run started in that pause replaces a formula that
// the paused one replaces again when it resumes, which throws "Cannot
// read properties of null (reading 'replaceChild')".
// So each run waits its turn on MathJax's own promise, and a failed run
// is caught so that it doesn't block the ones after it.
function typesetMath() {
  if (window.MathJax && MathJax.typesetPromise) {
    MathJax.startup.promise = MathJax.startup.promise
      .then(() => MathJax.typesetPromise())
      .catch((error) => console.error("MathJax could not typeset:", error));
  }
}
if (document.readyState === "loading") {
  document.addEventListener("DOMContentLoaded", typesetMath);
} else {
  typesetMath();
}
if (typeof document$ !== "undefined" && document$.subscribe) {
  document$.subscribe(typesetMath);
}
