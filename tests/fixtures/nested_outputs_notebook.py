import marimo

app = marimo.App()


@app.cell(hide_code=True)
def _():
    import marimo as mo

    class Bundle:
        def __init__(self, html):
            self.html = html

        def _repr_mimebundle_(self, include=None, exclude=None):
            return {"text/html": self.html, "text/plain": "the plain fallback"}

    return Bundle, mo


@app.cell(hide_code=True)
def _(mo):
    mo.md(rf"""
    Text before a stack, $a_1$.

    {mo.vstack([mo.md(r"Stacked in text: $a_2<a_3$")])}

    Mid-line {mo.hstack([mo.md(r"$a_4$")])} and on.

    {mo.ui.table([{"name": "row_one"}], label=r"Table in text: $a_5$", selection=None)}

    - an item {mo.callout(mo.md(r"In an item: $a_6$, `x_1 * x_2`"), kind="warn")}

    | column | other |
    |---|---|
    | {mo.callout("one | two")} | beside it |

    {mo.ui.tabs({"tab": "first set"})} {mo.ui.tabs({"tab": "second set"})}

    A slider {mo.ui.slider(1, 3)} and the word `<marimo-table>`.
    """)
    return


@app.cell(hide_code=True)
def _(Bundle, mo):
    Bundle(mo.md(r"In a bundle: $b_1$").text)
    return


@app.cell(hide_code=True)
def _(Bundle, mo):
    Bundle(mo.callout("A callout in a bundle").text)
    return


@app.cell(hide_code=True)
def _(mo):
    mo.vstack(
        [
            mo.callout(mo.md(r"In a stack: $c_1$"), kind="danger", title="A <title>"),
            mo.callout(mo.vstack([mo.callout("In a callout")])),
            mo.ui.tabs({"tab": mo.callout("In a tab")}),
        ]
    )
    return


@app.cell(hide_code=True)
def _(mo):
    mo.accordion(
        {
            r"First **label** $d_1$": "first item",
            "Second label": mo.accordion({"Inner label": mo.callout("In an accordion")}),
        },
        expanded=["Second label"],
    )
    return


@app.cell(hide_code=True)
def _(mo):
    mo.hstack(
        [
            mo.stat(1234.125, label="Synapses", caption="up", direction="increase"),
            mo.stat("many", bordered=True, slot=mo.md(r"Slot: $e_1$")),
        ]
    )
    return


@app.cell(hide_code=True)
def _(mo):
    mo.ui.table([{"cell": mo.md(r"**bold** $f_1$")}], label="A lone table", selection=None)
    return


@app.cell(hide_code=True)
def _(mo):
    [mo.callout("In a list")]
    return


@app.cell(hide_code=True)
def _(mo):
    mo.ui.range_slider(1, 3)
    return


@app.cell(hide_code=True)
def _(mo):
    mo.md(f"{'&lt;marimo-notebook&gt;'} is **no** tag, &lt;script&gt;run()&lt;/script&gt;.")
    return


@app.cell(hide_code=True)
def _(mo):
    mo.hstack(
        [
            mo.ui.table([{"cell": mo.md("&lt;script&gt;cell()&lt;/script&gt;")}], selection=None),
            mo.stat(1, slot=mo.md("<b>Slot</b> **that starts with a tag**")),
        ]
    )
    return


@app.cell(hide_code=True)
def _(mo):
    mo.md(f"""
    A tag nothing closes, <marimo-accordion data-x='1'>, and one in code,
    `<marimo-callout-output data-kind='1'>`, then {mo.callout("After unclosed tags")}

    `<marimo-callout-output data-html='"inline"'></marimo-callout-output>`

    1. An item with a fence

        ```html
        <marimo-callout-output data-html='"fenced"'></marimo-callout-output>
        <marimo-tex class="arithmatex">||(q_1||)</marimo-tex>
        ```
    """)
    return


@app.cell(hide_code=True)
def _(mo):
    mo.md(f"""
    A `<marimo-callout-output>` opens {mo.callout("Between two mentions")} and closes:

    ```html
    </marimo-callout-output>
    ```

    Raw <pre>{mo.callout("In a raw pre")}</pre>
    """)
    return


@app.cell(hide_code=True)
def _(mo):
    _raw = "<style>.a > b { content: '*_x_*' }</style><script>g = 1 < 2 && '*y*';</script>"
    mo.md(f"Mid-line {mo.callout(mo.Html(_raw + 'Styled callout'))} and on.")
    return


@app.cell(hide_code=True)
def _(mo):
    mo.ui.table([{"n": n} for n in range(150)], pagination=False, label="All the rows")
    return


if __name__ == "__main__":
    app.run()
