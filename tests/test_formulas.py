"""Formulas in a cell's HTML output reach the page as arithmatex markup.

marimo's ipynb export wrote them as ``$…$`` and left the ones in attributes as
``<marimo-tex>``; nothing on a static page typesets either.
"""

from __future__ import annotations

import re
from pathlib import Path

FIXTURE = Path(__file__).parent / "fixtures" / "formula_notebook.py"


def test_every_formula_is_typeset_and_nothing_else_is(build_page) -> None:
    page = build_page(FIXTURE)
    formulas = [tag.extract().get_text() for tag in page.select(".arithmatex")]
    assert formulas == [
        r"\(a_1 = 1\)",
        r"\(b_1 < 2\)",
        r"\[b_2 = \frac{1}{2}\]",
        r"\(b_3\)",
        r"\(c_1<c_2\)",
        r"\(c_3\)",
        r"\(d_1\)",
    ]
    assert len(page.select(".marimo-book-callout table")) == 1
    rest = page.get_text()
    assert "prices of $5 and $6, code $PATH$" in rest
    assert "Callout: , and after it." in rest
    assert "||" not in rest
    assert not page.find(re.compile("^marimo-"))
