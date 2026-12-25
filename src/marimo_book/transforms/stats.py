"""Static rendering of marimo's ``<marimo-stat>`` (``mo.stat``).

The layout and the number format follow marimo's frontend
(``frontend/src/plugins/layout/StatPlugin.tsx``).
"""

from __future__ import annotations

import html
from decimal import ROUND_HALF_UP, Decimal, localcontext

_ARROWS = {"increase": "▲", "decrease": "▼"}


def render_stat(
    value: str | int | float | bool | None,
    *,
    label: str | None,
    caption: str | None,
    direction: str | None,
    target_direction: str | None,
    bordered: bool,
    slot_html: str | None,
) -> str:
    """Render a statistic: its label, its value, and its caption with an arrow.

    The arrow is drawn as good news when ``direction`` is the
    ``target_direction``. As in marimo, it needs a caption to show.
    """
    border = " marimo-book-stat-bordered" if bordered else ""
    parts = [f'<div class="marimo-book-stat{border}">']
    if label:
        parts.append(f'<div class="marimo-book-stat-label">{html.escape(label)}</div>')
    parts.append(f'<div class="marimo-book-stat-value">{_format_value(value)}</div>')
    if slot_html:
        parts.append(f'<div class="marimo-book-stat-slot">{slot_html}</div>')
    if caption:
        arrow = ""
        if direction in _ARROWS:
            news = "good" if direction == target_direction else "bad"
            arrow = f'<span class="marimo-book-stat-{news}">{_ARROWS[direction]}</span> '
        parts.append(f'<div class="marimo-book-stat-caption">{arrow}{html.escape(caption)}</div>')
    parts.append("</div>")
    return "".join(parts)


def _format_value(value: str | int | float | bool | None) -> str:
    """Write a number grouped by thousands with at most two decimals."""
    if value is None:
        return "<i>No value</i>"
    if isinstance(value, float):
        with localcontext(rounding=ROUND_HALF_UP):
            return format(Decimal(repr(value)), ",.2f").rstrip("0").rstrip(".")
    if isinstance(value, int) and not isinstance(value, bool):
        return format(value, ",")
    return html.escape(str(value))
