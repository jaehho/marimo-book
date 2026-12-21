import marimo

app = marimo.App()


@app.cell
def _():
    import marimo as mo

    return (mo,)


@app.cell(hide_code=True)
def _(mo):
    mo.stop(True, mo.md("Stopped on purpose."))
    stopped = 1
    return (stopped,)


@app.cell(hide_code=True)
def _(mo, stopped):
    mo.md(f"Below the stop: {stopped}")
    return


@app.cell
def _(stopped):
    stopped + 1
    return


if __name__ == "__main__":
    app.run()
