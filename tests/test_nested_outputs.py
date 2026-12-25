"""marimo's elements render wherever in an output they sit, as the notebook shows them.

Every page is built from a real export, since marimo's ipynb export rewrites
or drops some of the elements before the page build sees them.
"""

from __future__ import annotations

import html
import json
import re
from pathlib import Path

import pytest
from bs4 import BeautifulSoup

from marimo_book.transforms.anywidgets import rewrite_anywidget_html
from marimo_book.transforms.stats import render_stat

FIXTURE = Path(__file__).parent / "fixtures" / "nested_outputs_notebook.py"


@pytest.fixture(scope="module")
def page(build_page) -> BeautifulSoup:
    return build_page(FIXTURE)


def _callout(page: BeautifulSoup, text: str) -> str:
    """The text of the innermost callout that holds ``text``."""
    callouts = [tag.get_text(" ", strip=True) for tag in page.select(".marimo-book-callout")]
    return min((callout for callout in callouts if text in callout), key=len)


def test_every_formula_is_typeset_once(page: BeautifulSoup) -> None:
    formulas = [tag.get_text() for tag in page.select(".arithmatex")]
    assert formulas == [
        r"\(a_1\)",
        r"\(a_2<a_3\)",
        r"\(a_4\)",
        r"\(a_5\)",
        r"\(a_6\)",
        r"\(b_1\)",
        r"\(c_1\)",
        r"\(d_1\)",
        r"\(e_1\)",
        r"\(f_1\)",
    ]
    for code in page.find_all("code"):
        assert not code.select(".arithmatex")


def test_elements_in_the_text_of_an_md_render(page: BeautifulSoup) -> None:
    table = page.select_one(".marimo-book-table")
    assert table.select_one("td").get_text() == "row_one"
    in_item = page.select_one("li .marimo-book-callout")
    assert in_item.select_one("code").get_text() == "x_1 * x_2"
    in_cell = page.select_one("td .marimo-book-callout")
    assert in_cell.get_text(strip=True) == "one | two"
    assert in_cell.find_parent("td").find_next_sibling("td").get_text() == "beside it"
    ids = [radio["id"] for radio in page.select(".tabbed-set > input")]
    assert len(ids) == len(set(ids))
    assert "the word <marimo-table>" in page.get_text()


def test_a_bundle_keeps_the_html_that_holds_an_element(page: BeautifulSoup) -> None:
    assert _callout(page, "A callout in a bundle")


@pytest.mark.parametrize(
    "text", ["In a stack", "In a callout", "In a tab", "In an accordion", "In a list"]
)
def test_a_callout_renders_inside_another_output(page: BeautifulSoup, text: str) -> None:
    assert _callout(page, text).startswith(("A <title>", text))


def test_a_callout_shows_its_title(page: BeautifulSoup) -> None:
    assert page.select_one(".admonition.danger > .admonition-title").get_text() == "A <title>"


def test_an_accordion_shows_its_labels_and_opens_the_expanded_item(page: BeautifulSoup) -> None:
    items = page.select("details")
    labels = [item.find("summary").get_text() for item in items]
    assert labels == [r"First label \(d_1\)", "Second label", "Inner label"]
    assert [item.has_attr("open") for item in items] == [False, True, False]
    assert items[0].get_text(" ", strip=True).endswith("first item")


def test_a_stat_shows_its_value_label_caption_and_slot(page: BeautifulSoup) -> None:
    first, second = page.select(".marimo-book-stat")[:2]
    assert first.get_text(" ", strip=True) == "Synapses 1,234.13 ▲ up"
    assert first.select_one(".marimo-book-stat-good")
    assert second.get_text(" ", strip=True) == r"many Slot: \(e_1\)"


def test_a_lone_table_shows_its_label_and_its_cells(page: BeautifulSoup) -> None:
    label = page.find(class_="marimo-book-label", string=re.compile("A lone table"))
    table = label.find_parent(class_="marimo-book-table")
    assert table.select_one("td strong").get_text() == "bold"


def test_no_element_shows_as_source_or_draws_nothing(page: BeautifulSoup) -> None:
    assert "data-initial-value" not in page.get_text()
    left = {tag.name for tag in page.find_all(re.compile("^marimo-"))}
    # A control has no static form; it is left out of sight. The accordion is
    # the tag that a text of the notebook opens and never closes.
    assert left <= {"marimo-range-slider", "marimo-accordion"}


def test_html_that_a_text_writes_about_stays_text(page: BeautifulSoup) -> None:
    text = page.get_text()
    assert "<marimo-notebook> is no tag, <script>run()</script>." in text
    assert "<script>cell()</script>" in text
    assert [tag.string for tag in page.find_all("script")] == ["g = 1 < 2 && '*y*';"]


def test_markdown_that_starts_with_a_tag_renders(page: BeautifulSoup) -> None:
    slot = page.select_one(".marimo-book-stat-slot strong", string="that starts with a tag")
    assert slot.get_text() == "that starts with a tag"


def test_elements_shown_as_code_stay_as_written(page: BeautifulSoup) -> None:
    code = [tag.get_text() for tag in page.find_all("code")]
    assert """<marimo-callout-output data-html='"inline"'></marimo-callout-output>""" in code
    fence = next(text for text in code if "fenced" in text)
    assert """<marimo-callout-output data-html='"fenced"'></marimo-callout-output>""" in fence
    assert '<marimo-tex class="arithmatex">||(q_1||)</marimo-tex>' in fence


def test_an_unclosed_tag_hides_no_element_after_it(page: BeautifulSoup) -> None:
    assert _callout(page, "After unclosed tags") == "After unclosed tags"


def test_an_element_between_two_tags_in_code_renders(page: BeautifulSoup) -> None:
    assert _callout(page, "Between two mentions") == "Between two mentions"


def test_an_element_in_a_pre_the_text_writes_renders(page: BeautifulSoup) -> None:
    assert page.select_one("pre .marimo-book-callout").get_text(strip=True) == "In a raw pre"


def test_scripts_and_styles_inside_a_line_stay_as_written(page: BeautifulSoup) -> None:
    assert page.find("style", string=".a > b { content: '*_x_*' }")
    assert _callout(page, "Styled callout") == "Styled callout"


def test_only_a_long_table_without_pages_scrolls(page: BeautifulSoup) -> None:
    boxes = page.select(".marimo-book-table-scrolls")
    assert [len(box.select("tbody tr")) for box in boxes] == [150]
    # Its label and row count stay in sight, out of the box.
    assert [child.name for child in boxes[0].children] == ["table"]


def test_an_element_beside_a_large_video_keeps_it() -> None:
    # lxml drops an attribute over 10 MB unless told not to.
    video = f"<video src='data:video/mp4;base64,{'A' * 10_100_000}'></video>"
    callout = f"<marimo-callout-output data-html='{html.escape(json.dumps(video))}'>"
    out = rewrite_anywidget_html(f"<div>{video}{callout}</marimo-callout-output><i>after</i></div>")
    assert len(out) > 20_200_000
    assert "<i>after</i>" in out


def test_a_table_that_does_not_decode_stops_no_other_element() -> None:
    broken = "<marimo-table data-data='&quot;./@file/1-x.json&quot;'></marimo-table>"
    callout = "<marimo-callout-output data-html='&quot;kept&quot;'></marimo-callout-output>"
    out = rewrite_anywidget_html(f"<div>{broken}{broken}{callout}</div>")
    assert out.count("<marimo-table") == 2
    assert "marimo-book-callout" in out


@pytest.mark.parametrize(
    ("value", "shown"),
    [(0.125, "0.13"), (1200, "1,200"), (2.0, "2"), (True, "True"), (None, "No value")],
)
def test_a_stat_writes_its_value_as_marimo_does(value: object, shown: str) -> None:
    stat = render_stat(
        value,
        label=None,
        caption=None,
        direction=None,
        target_direction=None,
        bordered=False,
        slot_html=None,
    )
    assert BeautifulSoup(stat, "lxml").get_text() == shown


def test_wasm_pages_keep_marimos_callouts_and_accordions() -> None:
    raw = (
        "<marimo-ui-element><marimo-accordion data-labels='[]'></marimo-accordion>"
        "<marimo-callout-output data-html='&quot;x&quot;'></marimo-callout-output>"
        "</marimo-ui-element>"
    )
    out = rewrite_anywidget_html(raw, keep_marimo_controls=True)
    assert "<marimo-accordion" in out
    assert "<marimo-callout-output" in out
