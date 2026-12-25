"""``mathjax.js`` never lets two MathJax runs overlap or typeset a formula twice."""

from __future__ import annotations

import json
import shutil
import subprocess
from pathlib import Path

import pytest

SCRIPT = Path(__file__).parents[1] / "src/marimo_book/assets/mathjax.js"

# A page as mathjax.js meets it: MathJax loaded, its own first run under way,
# and document$ emitting once at load and once per instant navigation. Each
# run takes a few milliseconds, and the run numbered by the last argument
# fails.
PAGE = """
const [script, failing] = process.argv.slice(1);
const log = { runs: 0, active: 0, most: 0, cleared: 0, unhandled: 0 };
async function run() {
  const number = ++log.runs;
  log.most = Math.max(log.most, ++log.active);
  await new Promise((resolve) => setTimeout(resolve, 5));
  log.active--;
  if (number === Number(failing)) throw new Error("an extension did not load");
}
globalThis.window = globalThis;
globalThis.MathJax = {
  startup: { promise: run() },
  typesetPromise: run,
  typesetClear: () => log.cleared++,
};
let ready, emit;
globalThis.document = {
  readyState: "loading",
  addEventListener: (_, listener) => (ready = listener),
};
globalThis.document$ = { subscribe: (listener) => (emit = listener)() };
console.error = () => {};
process.on("unhandledRejection", () => log.unhandled++);
require(script);
ready();
const settled = () => MathJax.startup.promise.catch(() => {});
settled()
  .then(() => emit())
  .then(settled)
  .then(() => console.log(JSON.stringify(log)));
"""


@pytest.mark.skipif(shutil.which("node") is None, reason="needs node")
@pytest.mark.parametrize("failing", [1, 3], ids=["MathJax's own run fails", "a later run fails"])
def test_runs_wait_for_each_other_and_outlive_a_failed_one(failing: int) -> None:
    # Overlapping runs replace the same formula twice, and the second throws
    # "Cannot read properties of null (reading 'replaceChild')".
    result = subprocess.run(
        ["node", "-e", PAGE, str(SCRIPT), str(failing)],
        capture_output=True,
        text=True,
        timeout=30,
        check=True,
    )
    log = json.loads(result.stdout)
    assert log == {"runs": 4, "active": 0, "most": 1, "cleared": 1, "unhandled": 0}


# MathJax 3's MathML reader and its adaptor, as far as mathjax.js meets them,
# with one <math> the page holds and one MathJax wrote for screen readers.
READER = """
class FindMathML {
  adaptor = { parent: (node) => node.parent, kind: (node) => node.kind };
  processMath(found) { return Array.from(found, (math) => math.name); }
}
globalThis.window = globalThis;
globalThis.MathJax = { _: { input: { mathml: { FindMathML: { FindMathML } } } } };
globalThis.document = { readyState: "loading", addEventListener: () => {} };
require(process.argv[1]);
const found = new Set([
  { name: "in the page", parent: { kind: "p" } },
  { name: "for screen readers", parent: { kind: "mjx-assistive-mml" } },
]);
console.log(JSON.stringify(new FindMathML().processMath(found)));
"""


@pytest.mark.skipif(shutil.which("node") is None, reason="needs node")
def test_mathml_reader_skips_the_copies_for_screen_readers() -> None:
    result = subprocess.run(
        ["node", "-e", READER, str(SCRIPT)],
        capture_output=True,
        text=True,
        timeout=30,
        check=True,
    )
    assert json.loads(result.stdout) == ["in the page"]
