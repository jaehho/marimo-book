import marimo

app = marimo.App()


@app.cell
def _():
    import marimo as mo

    return (mo,)


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""Alone: $a_1 = 1$""")
    return


@app.cell(hide_code=True)
def _(mo):
    mo.vstack(
        [
            mo.md(r"""
            Stacked: $b_1 < 2$, prices of \$5 and \$6, code `$PATH$`.

            $$b_2 = \frac{1}{2}$$
            """),
            mo.ui.table([{"x": 1}], label=r"Label: $b_3$", selection=None),
            mo.ui.text(label="An input box"),
        ]
    )
    return


@app.cell(hide_code=True)
def _(mo):
    mo.callout(mo.md(r"""Callout: $c_1<c_2$, and after it."""))
    return


@app.cell(hide_code=True)
def _(mo):
    mo.callout(mo.vstack([mo.ui.table([{"y": 2}], label=r"In a callout: $c_3$", selection=None)]))
    return


@app.cell(hide_code=True)
def _(mo):
    mo.ui.tabs({"Tab": mo.md(r"""Tab: $d_1$""")})
    return


if __name__ == "__main__":
    app.run()
