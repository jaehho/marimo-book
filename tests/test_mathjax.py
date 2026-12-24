"""``mathjax.js`` never lets two MathJax runs overlap."""

from __future__ import annotations

import json
import shutil
import subprocess
from pathlib import Path

import pytest

SCRIPT = Path(__file__).parents[1] / "src/marimo_book/assets/mathjax.js"

# A page as mathjax.js meets it: MathJax loaded, its own first run under way,
# and document$ emitting once at load and once per instant navigation. Each
# run takes a few milliseconds and the third one fails.
PAGE = """
const wait = () => new Promise((resolve) => setTimeout(resolve, 5));
const log = { runs: 0, active: 0, most: 0, reported: 0, unhandled: 0 };
async function run() {
  const number = ++log.runs;
  log.most = Math.max(log.most, ++log.active);
  await wait();
  log.active--;
  if (number === 3) throw new Error("a formula MathJax cannot typeset");
}
globalThis.window = globalThis;
globalThis.MathJax = { startup: { promise: run() }, typesetPromise: run };
let ready, emit;
globalThis.document = {
  readyState: "loading",
  addEventListener: (_, listener) => (ready = listener),
};
globalThis.document$ = { subscribe: (listener) => (emit = listener)() };
console.error = () => log.reported++;
process.on("unhandledRejection", () => log.unhandled++);
require(process.argv[1]);
ready();
setTimeout(emit, 100);
setTimeout(() => console.log(JSON.stringify(log)), 200);
"""


@pytest.mark.skipif(shutil.which("node") is None, reason="needs node")
def test_runs_wait_for_each_other_and_outlive_a_failed_one():
    # Overlapping runs replace the same formula twice, and the second throws
    # "Cannot read properties of null (reading 'replaceChild')".
    result = subprocess.run(
        ["node", "-e", PAGE, str(SCRIPT)],
        capture_output=True,
        text=True,
        timeout=30,
        check=True,
    )
    log = json.loads(result.stdout)
    assert log == {"runs": 4, "active": 0, "most": 1, "reported": 1, "unhandled": 0}
