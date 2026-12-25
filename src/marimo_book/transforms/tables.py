"""Static rendering of marimo's ``<marimo-table>``.

marimo shows ``mo.ui.table`` and every dataframe output as this element, and
its frontend draws the table from the rows the kernel inlined in
``data-data``: the first page only (``page_size`` rows, 10 by default). The
other rows come from the kernel as the reader pages, searches or sorts. A
static page has neither frontend nor kernel, so the table is rendered here
as plain HTML of that first page, under the table's label, with a line that
says how many of the table's rows it shows. A lazy table (``mo.ui.table.lazy``,
a LazyFrame) inlines no rows at all, so only its label and that line remain.

Columns and cells follow marimo's frontend
(``frontend/src/components/data-table/columns.tsx`` and
``plugins/impl/DataTablePlugin.tsx``): at most ``max-columns`` columns,
numbers at full precision grouped by thousands, the values of a ``number``
column padded to the longest fraction on the page, ``None`` for a null,
``True``/``False`` for a boolean.
"""

from __future__ import annotations

import html
import json
from collections.abc import Mapping, Sequence
from decimal import Decimal
from typing import Any, NamedTuple

from .mime_outputs import render_markdown

# The column marimo adds for row selection; its frontend never shows it
# (``INDEX_COLUMN_NAME`` there).
ROW_ID_COLUMN = "_marimo_row_id"
NUMERIC_TYPES = frozenset({"number", "integer"})
# How marimo's frontend writes the special floats its kernel sends as strings.
NUMERIC_STRING_SPECIALS = {"NaN": "NaN", "Infinity": "inf", "-Infinity": "-inf"}
# A table without pages that has more rows than this scrolls in marimo's
# frontend (``MIN_ROWS_TO_VIRTUALIZE`` there).
MAX_ROWS_WITHOUT_SCROLLING = 100
# Rows marimo's frontend samples to infer the columns of a table without field types.
INFERENCE_SAMPLE_SIZE = 10


class TableColumn(NamedTuple):
    """A column as marimo's frontend shows it, with marimo's field type
    (``number``, ``integer``, ``string``, …) when the table has one."""

    name: str
    data_type: str | None


def table_columns(
    field_types: Sequence[Sequence[Any]],
    row_headers: Sequence[Sequence[Any]],
    hidden_columns: Sequence[str],
    rows: Sequence[Mapping[str, Any]],
    *,
    max_columns: int | None,
) -> list[TableColumn]:
    """List the columns marimo's frontend shows, in its order.

    ``field_types`` and ``row_headers`` are marimo's ``[name, [type, dtype]]``
    pairs. Row headers come first, then the first ``max_columns`` other
    columns (all of them when ``None``), whose cells are the only ones marimo
    inlined; the row-id column and ``hidden_columns`` are left out. A table
    without field types (a list of dicts) infers them from its rows.
    """
    if not field_types:
        field_types = infer_field_types(rows)
    if max_columns is not None:
        field_types = field_types[:max_columns]
    types = {pair[0]: pair[1][0] for pair in (*row_headers, *field_types)}
    names = [pair[0] for pair in row_headers]
    names += [pair[0] for pair in field_types if pair[0] not in names]
    hidden = {ROW_ID_COLUMN, *hidden_columns}
    return [TableColumn(name, types.get(name)) for name in names if name not in hidden]


def infer_field_types(rows: Sequence[Mapping[str, Any]]) -> list[list[Any]]:
    """Infer ``[name, [type]]`` pairs from a table's rows, as marimo's frontend does.

    Every key of up to 10 evenly spaced rows becomes a column, typed by its
    last non-null value.
    """
    types: dict[str, str] = {}
    for row in uniform_sample(rows, INFERENCE_SAMPLE_SIZE):
        for name, value in row.items():
            if name not in types or value is not None:
                types[name] = infer_data_type(value)
    return [[name, [data_type]] for name, data_type in types.items()]


def uniform_sample(items: Sequence[Any], sample_size: int) -> list[Any]:
    """Pick ``sample_size`` evenly spaced items, always the last, as marimo's frontend does."""
    if len(items) <= sample_size:
        return list(items)
    step = len(items) / sample_size
    return [items[int(i * step)] for i in range(sample_size - 1)] + [items[-1]]


def infer_data_type(value: Any) -> str:
    """Name a value's marimo field type, as marimo's frontend infers it."""
    if isinstance(value, bool):
        return "boolean"
    if isinstance(value, (int, float)):
        return "number"
    if isinstance(value, str):
        return "string"
    return "unknown"


def render_table(
    rows: Sequence[Mapping[str, Any]],
    columns: Sequence[TableColumn],
    *,
    label_html: str | None,
    total_rows: int | str | None,
    banner_text: str | None,
    lazy: bool,
    paginated: bool = True,
) -> str:
    """Render a table's inlined rows as HTML under its label.

    ``total_rows`` is the table's row count as marimo reports it (an int, or
    ``"too_many"`` for a lazy table); ``banner_text`` is marimo's note on
    clamped columns. A long table that is not ``paginated`` holds every row,
    and scrolls in a box as marimo's does.
    """
    scrolls = not paginated and len(rows) > MAX_ROWS_WITHOUT_SCROLLING
    parts = ['<div class="marimo-book-table">']
    if label_html:
        parts.append(f'<div class="marimo-book-label">{label_html}</div>')
    if columns:
        digits = fraction_digits(rows, columns)
        if scrolls:
            parts.append('<div class="marimo-book-table-scrolls">')
        parts.append("<table><thead><tr>")
        parts += [f"<th{_align(column)}>{html.escape(column.name)}</th>" for column in columns]
        parts.append("</tr></thead><tbody>")
        for row in rows:
            cells = (
                f"<td{_align(column)}>"
                + format_cell(row.get(column.name), column.data_type, digits.get(column.name))
                + "</td>"
                for column in columns
            )
            parts.append(f"<tr>{''.join(cells)}</tr>")
        parts.append("</tbody></table>")
        if scrolls:
            parts.append("</div>")
    rows_line = (
        "Rows show only in a running notebook"
        if lazy
        else describe_row_count(len(rows), total_rows)
    )
    if banner_text:
        rows_line = f"{rows_line}. {html.escape(banner_text)}"
    parts.append(f'<p class="marimo-book-table-rows">{rows_line}</p></div>')
    return "".join(parts)


def describe_row_count(shown: int, total_rows: int | str | None) -> str:
    """Say how many of a table's rows the page shows."""
    total = total_rows if isinstance(total_rows, int) and total_rows >= shown else shown
    if total > shown:
        return f"{shown:,} of {total:,} rows"
    return f"{total:,} row" if total == 1 else f"{total:,} rows"


def fraction_digits(
    rows: Sequence[Mapping[str, Any]], columns: Sequence[TableColumn]
) -> dict[str, int]:
    """Count the longest fraction among each ``number`` column's values.

    Values JavaScript writes with an exponent (below 1e-6 or from 1e21) are
    left out, as marimo's frontend counts the digits after the ``.`` of
    ``String(value)``.
    """
    return {
        column.name: max(
            (
                _count_fraction_digits(value)
                for row in rows
                if _is_finite_number(value := row.get(column.name))
                and (value == 0 or 1e-6 <= abs(value) < 1e21)
            ),
            default=0,
        )
        for column in columns
        if column.data_type == "number"
    }


def format_cell(value: Any, data_type: str | None, digits: int | None) -> str:
    """Write one cell's value as HTML, as marimo's frontend shows it."""
    if value is None:
        return '<span class="marimo-book-table-null">None</span>'
    if isinstance(value, bool):
        return str(value)
    if isinstance(value, (int, float)):
        return _format_number(value, digits)
    if isinstance(value, str):
        if data_type in NUMERIC_TYPES and value in NUMERIC_STRING_SPECIALS:
            return NUMERIC_STRING_SPECIALS[value]
        return html.escape(value)
    if isinstance(value, Mapping) and "mimetype" in value and "data" in value:
        return _format_mime_cell(value["mimetype"], value["data"])
    return html.escape(json.dumps(value))


def _format_number(value: int | float, min_digits: int | None) -> str:
    """Write a number in full, its fraction padded to ``min_digits``."""
    if not _is_finite_number(value):
        return "NaN" if value != value else ("inf" if value > 0 else "-inf")
    digits = max(_count_fraction_digits(value), min_digits or 0)
    return format(_shortest_decimal(value), f",.{digits}f")


def _format_mime_cell(mimetype: Any, data: Any) -> str:
    if not isinstance(data, str):
        return html.escape(json.dumps(data))
    if mimetype == "text/html":
        return data
    if mimetype == "text/markdown":
        return render_markdown(data)
    if isinstance(mimetype, str) and mimetype.startswith("image/"):
        return f'<img src="{html.escape(data)}" alt="">'
    return html.escape(data)


def _count_fraction_digits(value: int | float) -> int:
    exponent = _shortest_decimal(value).normalize().as_tuple().exponent
    return max(0, -exponent) if isinstance(exponent, int) else 0


def _shortest_decimal(value: int | float) -> Decimal:
    """The decimal a float's shortest repr names, which JavaScript shows too.

    Formatting the float itself would print its binary expansion
    (``f"{2.675:.16f}"`` is ``2.6749999999999998``).
    """
    return Decimal(repr(value)) if isinstance(value, float) else Decimal(value)


def _is_finite_number(value: Any) -> bool:
    return (
        isinstance(value, (int, float))
        and not isinstance(value, bool)
        and value == value
        and value not in (float("inf"), float("-inf"))
    )


def _align(column: TableColumn) -> str:
    return ' style="text-align: right"' if column.data_type in NUMERIC_TYPES else ""
