"""Content-level link rewrites applied to both Markdown and marimo output.

Three small fixes that pay off across the whole book:

- ``rewrite_ipynb_links`` rewrites ``[text](Foo.ipynb)`` → ``[text](Foo.md)``
  when ``Foo.md`` exists among the staged pages. After the marimo-book
  preprocessor converts ``.py`` → ``.md``, any in-notebook prose that linked
  to a sibling as ``Connectivity.ipynb`` would otherwise 404.
- ``rewrite_file_query_links`` rewrites ``[text](?file=Foo.py)`` →
  ``[text](Foo.md)`` when ``Foo.md`` exists among the staged pages.
  ``?file=`` opens a notebook in the marimo app and is inert on a
  static page. Given ``file_query_root``, the path resolves from that
  folder, as marimo resolves it from the folder its server serves. An
  ``href="?file=..."`` in HTML becomes the page's URL instead, since
  mkdocs turns a ``.md`` path into a URL only in a Markdown link, and so
  does a ``?file=`` link among the strings of an anywidget's state.
- ``rewrite_parent_image_paths`` rewrites ``(../images/...)`` → ``(images/...)``
  when a content file originally at ``content/foo.md`` referenced
  ``../images/bar.pdf`` to reach a sibling at repo-root ``images/bar.pdf``.
  Once we flatten ``content/*.md`` into ``docs/*.md`` (with ``docs/images/``
  beside it), the ``../`` is wrong — mkdocs even suggests the fix in its
  warning text.

All transforms are regex-based, safe on HTML, and idempotent.
"""

from __future__ import annotations

import posixpath
import re

# ``[text](target)`` where target is an in-tree ``.ipynb`` reference (not an
# absolute URL and not a fragment-only link). Captures the text, path, and
# trailing fragment/query so we can stitch the replacement back together.
_IPYNB_LINK_RE = re.compile(
    r"""
    (?P<prefix>\]\()           # opening ]( of a Markdown link
    (?!https?://)              # skip absolute URLs
    (?!/)                      # skip root-relative paths
    (?P<path>[^)#?\s]+\.ipynb) # the .ipynb path
    (?P<suffix>[)#?])          # trailing )  #fragment  or ?query
    """,
    re.VERBOSE,
)


def rewrite_ipynb_links(markdown: str, md_basenames: set[str]) -> str:
    """Rewrite ``.ipynb`` cross-refs to ``.md`` when the target page exists.

    ``md_basenames`` is the set of page names (without extension, without
    directory) that the preprocessor staged. Links whose stem isn't in that
    set are left alone — they might be intentional references to an outside
    .ipynb (e.g. downloadable examples).
    """

    def sub(match: re.Match) -> str:
        path = match.group("path")
        # Strip any directory component for the basename test.
        stem = path.rsplit("/", 1)[-1][: -len(".ipynb")]
        if stem not in md_basenames:
            return match.group(0)
        new_path = path[: -len(".ipynb")] + ".md"
        return match.group("prefix") + new_path + match.group("suffix")

    return _IPYNB_LINK_RE.sub(sub, markdown)


# ``[text](?file=Foo.py)`` — marimo's notebook-file query. Path and
# trailing fragment/query are kept so the replacement can stitch them back.
_FILE_QUERY_MD_RE = re.compile(
    r"""
    (?P<prefix>\]\()               # opening ]( of a Markdown link
    (?!https?://)                  # skip absolute URLs
    \?file=                        # marimo's notebook-file query param
    (?P<path>[^)#?\s]+?)(?:\.py)?  # notebook path, .py optional
    (?P<suffix>[)#?])              # trailing )  #fragment  or ?query
    """,
    re.VERBOSE,
)

_FILE_QUERY_HTML_RE = re.compile(
    r"""
    (?P<prefix>\bhref\s*=\s*["'])  # href="  or  href='
    (?!https?://)                  # skip absolute URLs
    \?file=
    (?P<path>[^"'#\s]+?)(?:\.py)?
    (?=["'#])                      # closing quote or #fragment
    """,
    re.VERBOSE,
)


# An anywidget's state, as the anywidget transform leaves it: JSON in a
# ``data-initial-value`` attribute, which BeautifulSoup writes single-quoted
# with raw ``"`` or, when the JSON holds a ``'``, double-quoted with
# ``&quot;``. Either way the attribute's own quote cannot occur inside it.
_WIDGET_STATE_RE = re.compile(
    r"""(?P<attr>\bdata-initial-value\s*=\s*)(?P<quote>["'])(?P<state>.*?)(?P=quote)""",
    re.DOTALL,
)

# A ``?file=`` link at the start of a JSON string in that state: the string
# is the link itself, or an HTML string's ``href=\"?file=...\"``.
_FILE_QUERY_STATE_RE = re.compile(
    r"""
    (?P<prefix>"|&quot;)           # opening quote, raw or as an entity
    \?file=
    (?P<path>[^"&#?\s\\]+?)(?:\.py)?
    (?=\\?(?:"|&quot;)|\#)        # closing quote (escaped in HTML) or #fragment
    """,
    re.VERBOSE,
)


def _page_url(md_path: str) -> str:
    """The directory URL mkdocs serves the page at ``md_path`` (a path under
    ``docs/``) from, rooted at ``/``: ``a/b.md`` is ``/a/b/`` and
    ``a/index.md`` is ``/a/`` (``use_directory_urls`` is mkdocs' default)."""
    stem = posixpath.splitext(md_path)[0]
    if posixpath.basename(stem) == "index":
        stem = posixpath.dirname(stem)
    return posixpath.join("/", stem, "")


def rewrite_file_query_links(
    markdown: str,
    md_basenames: set[str],
    *,
    page: str | None = None,
    file_query_root: str | None = None,
) -> str:
    """Rewrite ``?file=stem.py`` cross-refs to ``stem.md`` when the page exists.

    ``md_basenames`` is the set of page names (without extension, without
    directory) that the preprocessor staged. Links whose stem isn't in that
    set are left alone.

    Without ``file_query_root`` a path resolves from the page's own folder.
    With it, ``page`` is the page's path under ``docs/`` and
    ``file_query_root`` the folder under ``docs/`` that ``?file=`` paths
    resolve from (``.`` for ``docs/`` itself); the link is then written
    relative to the page, so ``?file=area/data.py`` on
    ``notebooks/area/topic/topic.md`` with root ``notebooks`` becomes
    ``../data.md``.

    mkdocs leaves an ``href`` in HTML as written, so the HTML form
    (``<a href="?file=...">``, which a cell with interpolated Markdown
    renders) gets the target page's URL relative to this page's URL
    instead: ``../../data/`` in the example above. Without ``page`` the
    page is taken to be the book's index. A ``?file=`` link in an
    anywidget's state (``data-initial-value``) gets that URL too, since
    the widget's own script puts it in the page.
    """

    def page_link(path: str) -> str:
        if file_query_root is None or page is None:
            return path + ".md"
        # Anchored at "/" so relpath never consults the working directory.
        target = posixpath.join("/", file_query_root, path + ".md")
        return posixpath.relpath(target, posixpath.join("/", posixpath.dirname(page)))

    def page_url(path: str) -> str:
        holder = page or "index.md"
        if file_query_root is not None and page is not None:
            folder = file_query_root
        else:
            folder = posixpath.dirname(holder)
        target = posixpath.normpath(posixpath.join(folder, path + ".md"))
        url = posixpath.relpath(_page_url(target), _page_url(holder))
        return "./" if url == "." else url + "/"

    def sub(match: re.Match) -> str:
        path = match.group("path")
        stem = path.rsplit("/", 1)[-1]
        if stem not in md_basenames:
            return match.group(0)
        return match.group("prefix") + page_link(path) + match.group("suffix")

    def sub_html(match: re.Match) -> str:
        path = match.group("path")
        stem = path.rsplit("/", 1)[-1]
        if stem not in md_basenames:
            return match.group(0)
        return match.group("prefix") + page_url(path)

    def sub_state(match: re.Match) -> str:
        state = _FILE_QUERY_STATE_RE.sub(sub_html, match.group("state"))
        return match.group("attr") + match.group("quote") + state + match.group("quote")

    markdown = _FILE_QUERY_MD_RE.sub(sub, markdown)
    markdown = _FILE_QUERY_HTML_RE.sub(sub_html, markdown)
    return _WIDGET_STATE_RE.sub(sub_state, markdown)


# Matches ``](../images/...)``, ``]("../images/...")``, and the same patterns
# inside HTML attributes. The leading ``../`` becomes unnecessary once the
# content tree is flattened from ``content/X.md`` to ``docs/X.md`` sitting
# next to ``docs/images/``.
_PARENT_IMAGE_MD_RE = re.compile(
    r"""
    (?P<prefix>\]\()            # Markdown link opener  (
    \.\./images/                # ../images/
    """,
    re.VERBOSE,
)

_PARENT_IMAGE_HTML_RE = re.compile(
    r"""
    (?P<prefix>\b(?:src|href)\s*=\s*["'])  # src="  or  href='
    \.\./images/                            # ../images/
    """,
    re.VERBOSE,
)


def rewrite_parent_image_paths(markdown: str) -> str:
    """Rewrite ``../images/<path>`` → ``images/<path>`` in links and HTML attrs.

    Applied to both Markdown link syntax ``[alt](../images/foo.png)`` and raw
    HTML attributes ``src="../images/foo.png"`` / ``href="../images/..."``.
    """
    markdown = _PARENT_IMAGE_MD_RE.sub(lambda m: m.group("prefix") + "images/", markdown)
    markdown = _PARENT_IMAGE_HTML_RE.sub(lambda m: m.group("prefix") + "images/", markdown)
    return markdown


def apply_link_rewrites(
    markdown: str,
    *,
    md_basenames: set[str] | None = None,
    page: str | None = None,
    file_query_root: str | None = None,
) -> str:
    """Run every link-rewrite transform in sequence."""
    if md_basenames:
        markdown = rewrite_ipynb_links(markdown, md_basenames)
        markdown = rewrite_file_query_links(
            markdown, md_basenames, page=page, file_query_root=file_query_root
        )
    markdown = rewrite_parent_image_paths(markdown)
    return markdown
