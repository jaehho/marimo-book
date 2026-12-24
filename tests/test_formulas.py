"""Formulas in a cell's HTML output reach the page as arithmatex markup.

marimo's ipynb export wrote them as ``$…$`` and left the ones in attributes as
``<marimo-tex>``; nothing on a static page typesets either.
"""

from __future__ import annotations

import re
from pathlib import Path

import markdown
from bs4 import BeautifulSoup

from marimo_book.shell import markdown_extensions
from marimo_book.transforms.marimo_export import cells_to_markdown, export_notebook

FIXTURE = Path(__file__).parent / "fixtures" / "formula_notebook.py"


def _build_page() -> BeautifulSoup:
    """The fixture's page as mkdocs would write it."""
    names, configs = [], {}
    for extension in markdown_extensions():
        settings = extension if isinstance(extension, dict) else {extension: {}}
        names.extend(settings)
        configs.update(settings)
    body = cells_to_markdown(export_notebook(FIXTURE))
    return BeautifulSoup(
        markdown.markdown(body, extensions=names, extension_configs=configs), "lxml"
    )


def test_every_formula_is_typeset_and_nothing_else_is() -> None:
    page = _build_page()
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
