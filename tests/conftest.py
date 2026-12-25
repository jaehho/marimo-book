"""Shared pytest configuration."""

from __future__ import annotations

from collections.abc import Callable
from pathlib import Path

import markdown
import pytest
from bs4 import BeautifulSoup

from marimo_book.shell import markdown_extensions
from marimo_book.transforms.marimo_export import cells_to_markdown, export_notebook

FIXTURES = Path(__file__).parent / "fixtures"


@pytest.fixture(autouse=True)
def _offline_pyodide_lock(monkeypatch: pytest.MonkeyPatch) -> None:
    """Point marimo's Pyodide lockfile resolver at a tiny local fixture.

    ``wasm_install_packages`` filters Pyodide-bundled packages out of the
    WASM micropip install list via ``marimo._pyodide.pyodide_constraints``,
    which otherwise fetches ``pyodide-lock.json`` from wasm.marimo.app. The
    fixture lists numpy/pandas/matplotlib/scipy as bundled so tests are
    deterministic and never touch the network.
    """
    monkeypatch.setenv("MARIMO_PYODIDE_LOCK_FILE", str(FIXTURES / "pyodide-lock.json"))


@pytest.fixture(scope="session")
def build_page() -> Callable[[Path], BeautifulSoup]:
    """Run a notebook and return its page as mkdocs would write it."""

    def _build(notebook: Path) -> BeautifulSoup:
        names, configs = [], {}
        for extension in markdown_extensions():
            settings = extension if isinstance(extension, dict) else {extension: {}}
            names.extend(settings)
            configs.update(settings)
        body = cells_to_markdown(export_notebook(notebook))
        return BeautifulSoup(
            markdown.markdown(body, extensions=names, extension_configs=configs), "lxml"
        )

    return _build
