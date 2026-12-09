import marimo

__generated_with = "0.26.1"
app = marimo.App(width="medium")


@app.cell(hide_code=True)
def _():
    import marimo as mo

    return (mo,)


@app.cell
def _(mo):
    rows = [{"cell type": f"T{i}", "synapses": 1000 * i + 0.5 * i} for i in range(12)]
    mo.vstack([mo.md("Above the table"), mo.ui.table(rows, page_size=5, label="Pairs by synapses")])
    return (rows,)


@app.cell
def _(mo, rows):
    mo.ui.tabs({"Table": mo.ui.table(rows[:3]), "Figure": mo.md("the figure")})
    return


if __name__ == "__main__":
    app.run()
