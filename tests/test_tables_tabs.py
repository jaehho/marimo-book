"""Static rendering of marimo's tables and tabs.

On a static page nothing drew ``<marimo-table>`` (every table showed no
rows), and Material mounted its own tabs on ``<marimo-tabs>``' ``data-tabs``
attribute and threw "Missing element: expected .tabbed-labels".
"""

from __future__ import annotations

from pathlib import Path

import marimo as mo
from bs4 import BeautifulSoup

from marimo_book.transforms.anywidgets import rewrite_anywidget_html
from marimo_book.transforms.marimo_export import cells_to_markdown, export_notebook
from marimo_book.transforms.tables import (
    TableColumn,
    describe_row_count,
    format_cell,
    render_table,
    table_columns,
)

FIXTURES = Path(__file__).parent / "fixtures"
ROWS = [{"cell type": f"T{i}", "synapses": 1000 * i + 0.5 * i} for i in range(12)]


# --- tables -----------------------------------------------------------------


def test_table_renders_first_page_under_its_label() -> None:
    raw = mo.ui.table(ROWS, page_size=5, label="**Pairs**").text
    soup = BeautifulSoup(rewrite_anywidget_html(raw), "lxml")
    assert soup.find("marimo-table") is None
    assert soup.find("marimo-ui-element") is None
    assert soup.select_one(".marimo-book-label strong").get_text() == "Pairs"
    assert [th.get_text() for th in soup.select("thead th")] == ["cell type", "synapses"]
    body = [[td.get_text() for td in tr.find_all("td")] for tr in soup.select("tbody tr")]
    assert body[:3] == [["T0", "0.0"], ["T1", "1,000.5"], ["T2", "2,001.0"]]
    assert len(body) == 5
    assert soup.select_one(".marimo-book-table-rows").get_text() == "5 of 12 rows"


def test_table_columns_follow_field_types_without_row_ids_or_hidden_columns() -> None:
    field_types = [["a", ["integer", "i64"]], ["_marimo_row_id", ["string", "str"]]]
    field_types.append(["b", ["string", "str"]])
    columns = table_columns(field_types, [], ["b"], [], max_columns=None)
    assert columns == [TableColumn("a", "integer")]


def test_table_columns_put_row_headers_first() -> None:
    columns = table_columns(
        [["v", ["number", "f64"]]], [["idx", ["string", "object"]]], [], [], max_columns=None
    )
    assert [column.name for column in columns] == ["idx", "v"]


def test_table_wider_than_max_columns_shows_only_inlined_columns() -> None:
    rows = [{f"c{i}": i for i in range(60)}]
    raw = mo.ui.table(rows).text
    soup = BeautifulSoup(rewrite_anywidget_html(raw), "lxml")
    assert len(soup.select("thead th")) == 50
    assert "None" not in soup.select_one("tbody").get_text()


def test_untyped_rows_take_every_key_and_the_last_non_null_type() -> None:
    columns = table_columns(
        [], [], [], [{"a": 1, "x": None}, {"a": 2, "b": 3, "x": 1.5}], max_columns=None
    )
    assert columns == [
        TableColumn("a", "number"),
        TableColumn("x", "number"),
        TableColumn("b", "number"),
    ]


def test_number_column_pads_to_its_longest_fraction() -> None:
    columns = [TableColumn("x", "number")]
    out = render_table(
        [{"x": 2.0}, {"x": 0.125}],
        columns,
        label_html=None,
        total_rows=2,
        banner_text=None,
        lazy=False,
    )
    cells = [td.get_text() for td in BeautifulSoup(out, "lxml").find_all("td")]
    assert cells == ["2.000", "0.125"]


def test_padded_floats_show_their_shortest_decimal_not_binary_noise() -> None:
    columns = [TableColumn("x", "number")]
    out = render_table(
        [{"x": 1 / 3}, {"x": 2.675}],
        columns,
        label_html=None,
        total_rows=2,
        banner_text=None,
        lazy=False,
    )
    cells = [td.get_text() for td in BeautifulSoup(out, "lxml").find_all("td")]
    assert cells == ["0.3333333333333333", "2.6750000000000000"]


def test_tiny_floats_do_not_pad_their_column() -> None:
    columns = [TableColumn("x", "number")]
    out = render_table(
        [{"x": 1e-7}, {"x": 1.5e-10}],
        columns,
        label_html=None,
        total_rows=2,
        banner_text=None,
        lazy=False,
    )
    cells = [td.get_text() for td in BeautifulSoup(out, "lxml").find_all("td")]
    assert cells == ["0.0000001", "0.00000000015"]


def test_cells_read_as_marimo_writes_them() -> None:
    assert format_cell(True, "boolean", None) == "True"
    assert format_cell(1234567, "integer", None) == "1,234,567"
    assert format_cell("NaN", "number", 0) == "NaN"
    assert format_cell("<b>", "string", None) == "&lt;b&gt;"
    assert "None" in format_cell(None, "string", None)
    assert format_cell({"mimetype": "text/html", "data": "<i>x</i>"}, None, None) == "<i>x</i>"
    assert (
        format_cell({"data": "foo", "x": 1}, None, None)
        == "{&quot;data&quot;: &quot;foo&quot;, &quot;x&quot;: 1}"
    )


def test_row_count_line() -> None:
    assert describe_row_count(10, 95147) == "10 of 95,147 rows"
    assert describe_row_count(3, 3) == "3 rows"
    assert describe_row_count(1, 1) == "1 row"
    assert describe_row_count(0, "too_many") == "0 rows"


def test_lazy_table_says_its_rows_need_a_running_notebook() -> None:
    out = render_table([], [], label_html=None, total_rows="too_many", banner_text=None, lazy=True)
    assert "<table" not in out
    assert "running notebook" in out


def test_undecodable_table_is_left_alone() -> None:
    raw = "<marimo-table data-data='&quot;./@file/1-x.json&quot;'></marimo-table>"
    assert "<marimo-table" in rewrite_anywidget_html(raw)


# --- tabs -------------------------------------------------------------------


def test_tabs_become_material_content_tabs() -> None:
    tabs = mo.ui.tabs(
        {"Table": mo.ui.table(ROWS[:3]), "**Figure**": mo.md("the figure")}, value="**Figure**"
    )
    soup = BeautifulSoup(rewrite_anywidget_html(tabs.text), "lxml")
    assert soup.find("marimo-tabs") is None
    tab_set = soup.select_one("div.tabbed-set.tabbed-alternate[data-tabs]")
    inputs = tab_set.find_all("input", recursive=False)
    labels = tab_set.select(":scope > .tabbed-labels > label")
    blocks = tab_set.select(":scope > .tabbed-content > .tabbed-block")
    assert len(inputs) == len(labels) == len(blocks) == 2
    assert [label["for"] for label in labels] == [i["id"] for i in inputs]
    assert len({i["name"] for i in inputs}) == 1
    assert [i.has_attr("checked") for i in inputs] == [False, True]
    assert labels[1].find("strong").get_text() == "Figure"
    assert blocks[0].find("table") is not None
    assert blocks[1].get_text() == "the figure"


def _input_ids(html_text: str) -> list[str]:
    return [i["id"] for i in BeautifulSoup(html_text, "lxml").find_all("input")]


def test_tab_sets_of_two_cells_get_distinct_ids() -> None:
    # A cell's own tab set arrives without its <marimo-ui-element> wrapper.
    raw = mo.ui.tabs({"a": "1", "b": "2"}).text
    bare = str(BeautifulSoup(raw, "html.parser").find("marimo-tabs"))
    first = rewrite_anywidget_html(bare, cell_source="mo.ui.tabs(first)")
    second = rewrite_anywidget_html(bare, cell_source="mo.ui.tabs(second)")
    assert len(set(_input_ids(first + second))) == 4


def test_tab_sets_of_one_output_get_distinct_ids() -> None:
    tabs = mo.ui.tabs({"a": "1", "b": "2"})
    out = rewrite_anywidget_html(mo.vstack([tabs, tabs]).text, cell_source="x")
    assert len(set(_input_ids(out))) == 4


def test_tab_ids_stay_put_across_builds() -> None:
    first = rewrite_anywidget_html(mo.ui.tabs({"a": "1"}).text, cell_source="x")
    second = rewrite_anywidget_html(mo.ui.tabs({"a": "1"}).text, cell_source="x")
    assert _input_ids(first) == _input_ids(second)


def test_more_tabs_than_material_draws_are_stacked() -> None:
    tabs = mo.ui.tabs({f"tab {i}": f"panel {i}" for i in range(21)})
    soup = BeautifulSoup(rewrite_anywidget_html(tabs.text), "lxml")
    assert soup.find(class_="tabbed-set") is None
    assert [label.get_text() for label in soup.select(".marimo-book-label")][-1] == "tab 20"
    assert "panel 20" in soup.get_text()


def test_wasm_pages_keep_marimos_tables_and_tabs() -> None:
    raw = mo.ui.tabs({"Table": mo.ui.table(ROWS[:3]), "b": "2"}).text
    out = rewrite_anywidget_html(raw, keep_marimo_controls=True)
    assert "<marimo-tabs" in out
    assert "<marimo-table" in out


# --- end to end through marimo's real exporter ------------------------------


def test_notebook_tables_and_tabs_render_statically() -> None:
    md = cells_to_markdown(export_notebook(FIXTURES / "tables_tabs_notebook.py"))
    assert "<marimo-table" not in md
    assert "<marimo-tabs" not in md
    assert md.count('class="marimo-book-table"') == 2
    assert "5 of 12 rows" in md
    assert "Pairs by synapses" in md
    assert md.count('class="tabbed-block"') == 2
