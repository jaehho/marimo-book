"""Tests for the link_rewrites transform."""

from __future__ import annotations

from marimo_book.transforms.link_rewrites import (
    apply_link_rewrites,
    rewrite_file_query_links,
    rewrite_ipynb_links,
    rewrite_parent_image_paths,
)

# --- rewrite_ipynb_links -----------------------------------------------------


def test_ipynb_link_rewritten_when_target_exists() -> None:
    md = "See [connectivity](Connectivity.ipynb) for details."
    out = rewrite_ipynb_links(md, {"Connectivity"})
    assert out == "See [connectivity](Connectivity.md) for details."


def test_ipynb_link_preserved_when_target_unknown() -> None:
    md = "See [example](ExternalExample.ipynb)."
    out = rewrite_ipynb_links(md, {"Connectivity"})
    assert out == md  # unchanged


def test_ipynb_link_with_fragment_rewritten() -> None:
    md = "See [this](GLM.ipynb#hrf) section."
    out = rewrite_ipynb_links(md, {"GLM"})
    assert out == "See [this](GLM.md#hrf) section."


def test_ipynb_link_with_directory_component_rewritten() -> None:
    md = "See [chapter](../other/Deep.ipynb)."
    out = rewrite_ipynb_links(md, {"Deep"})
    assert out == "See [chapter](../other/Deep.md)."


def test_absolute_url_ipynb_left_alone() -> None:
    md = "See [original](https://colab.google/Foo.ipynb)."
    out = rewrite_ipynb_links(md, {"Foo"})
    assert out == md  # absolute URL skipped


# --- rewrite_file_query_links ------------------------------------------------


def test_file_query_link_rewritten_when_target_exists() -> None:
    md = "See [`next`](?file=next.py) for details."
    out = rewrite_file_query_links(md, {"next"})
    assert out == "See [`next`](next.md) for details."


def test_file_query_link_preserved_when_target_unknown() -> None:
    md = "See [example](?file=external.py)."
    out = rewrite_file_query_links(md, {"next"})
    assert out == md  # unchanged


def test_file_query_link_with_fragment_rewritten() -> None:
    md = "See [this](?file=GLM.py#hrf) section."
    out = rewrite_file_query_links(md, {"GLM"})
    assert out == "See [this](GLM.md#hrf) section."


def test_file_query_link_without_py_suffix_rewritten() -> None:
    md = "See [`next`](?file=next) for details."
    out = rewrite_file_query_links(md, {"next"})
    assert out == "See [`next`](next.md) for details."


def test_absolute_url_file_query_left_alone() -> None:
    md = "See [original](https://example.com/?file=Foo.py)."
    out = rewrite_file_query_links(md, {"Foo"})
    assert out == md  # absolute URL skipped


def test_file_query_html_href_rewritten() -> None:
    md = '<a href="?file=next.py"><code>next</code></a>'
    out = rewrite_file_query_links(md, {"next"})
    assert out == '<a href="next/"><code>next</code></a>'


def test_file_query_link_resolves_from_root() -> None:
    md = "[data](?file=area/data.py#cells) and [b](?file=area/topic/b.py)"
    out = rewrite_file_query_links(
        md, {"data", "b"}, page="notebooks/area/topic/a.md", file_query_root="notebooks"
    )
    assert out == "[data](../data.md#cells) and [b](b.md)"


def test_file_query_html_href_resolves_from_root() -> None:
    md = '<a href="?file=area/data.py#cells">data</a>'
    out = rewrite_file_query_links(
        md, {"data"}, page="notebooks/area/topic/a.md", file_query_root="notebooks"
    )
    assert out == '<a href="../../data/#cells">data</a>'


def test_file_query_html_href_from_and_to_an_index_page() -> None:
    md = '<a href="?file=area/index.py">area</a> <a href="?file=area/data.py">data</a>'
    out = rewrite_file_query_links(
        md, {"index", "data"}, page="notebooks/area/index.md", file_query_root="notebooks"
    )
    assert out == '<a href="./">area</a> <a href="data/">data</a>'


def test_file_query_root_at_docs_top() -> None:
    md = "[b](?file=area/b.py)"
    out = rewrite_file_query_links(md, {"b"}, page="index.md", file_query_root=".")
    assert out == "[b](area/b.md)"


def test_file_query_links_in_widget_state_become_page_urls() -> None:
    # BeautifulSoup double-quotes the attribute with &quot; when the JSON
    # holds a ', and single-quotes it with raw " otherwise.
    md = (
        '<div data-initial-value="{&quot;link&quot;: &quot;?file=area/data.py#cells&quot;,'
        " &quot;note&quot;: &quot;it's&quot;}\"></div>\n"
        '<div data-initial-value=\'{"tip": "<a href=\\"?file=area/topic/b.py\\">b</a>"}\'></div>'
    )
    out = rewrite_file_query_links(
        md, {"data", "b"}, page="notebooks/area/topic/a.md", file_query_root="notebooks"
    )
    assert out == (
        '<div data-initial-value="{&quot;link&quot;: &quot;../../data/#cells&quot;,'
        " &quot;note&quot;: &quot;it's&quot;}\"></div>\n"
        '<div data-initial-value=\'{"tip": "<a href=\\"../b/\\">b</a>"}\'></div>'
    )


def test_file_query_strings_outside_widget_state_left_alone() -> None:
    md = '<span class="s2">&quot;?file=b.py&quot;</span> <div data-x="&quot;?file=b.py&quot;">'
    assert rewrite_file_query_links(md, {"b"}) == md


# --- rewrite_parent_image_paths ----------------------------------------------


def test_parent_image_in_markdown_link_rewritten() -> None:
    md = "![alt](../images/foo.png)"
    out = rewrite_parent_image_paths(md)
    assert out == "![alt](images/foo.png)"


def test_parent_image_in_html_src_rewritten() -> None:
    md = '<img src="../images/foo.png" />'
    out = rewrite_parent_image_paths(md)
    assert out == '<img src="images/foo.png" />'


def test_parent_image_in_html_href_rewritten() -> None:
    md = '<a href="../images/lectures/slides.pdf">slides</a>'
    out = rewrite_parent_image_paths(md)
    assert out == '<a href="images/lectures/slides.pdf">slides</a>'


def test_non_parent_images_left_alone() -> None:
    md = "![ok](images/foo.png) [also ok](/images/foo.png)"
    out = rewrite_parent_image_paths(md)
    assert out == md  # no ../ to rewrite


# --- apply_link_rewrites (integration) --------------------------------------


def test_apply_link_rewrites_runs_all() -> None:
    md = (
        "[a](GLM.ipynb) [b](?file=next.py) and ![fig](../images/bar.png)"
    )
    out = apply_link_rewrites(md, md_basenames={"GLM", "next"})
    assert "[a](GLM.md)" in out
    assert "[b](next.md)" in out
    assert "![fig](images/bar.png)" in out


def test_apply_link_rewrites_without_basenames_skips_page_links() -> None:
    md = "[x](GLM.ipynb) [y](?file=next.py) and ![f](../images/bar.png)"
    out = apply_link_rewrites(md, md_basenames=None)
    assert "GLM.ipynb" in out  # ipynb untouched
    assert "?file=next.py" in out  # file query untouched
    assert "images/bar.png" in out  # image path still rewritten
