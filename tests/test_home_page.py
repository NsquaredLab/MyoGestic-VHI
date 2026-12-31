"""The front page of the website, overrides/home.html, is no Markdown, so the strict docs build doesn't check its links.

    uv run --group test pytest tests/test_home_page.py
"""

import pathlib
import re

REPO = pathlib.Path(__file__).resolve().parent.parent
PAGE = (REPO / "overrides/home.html").read_text(encoding="utf-8")


def test_every_link_into_the_docs_leads_to_a_page_or_a_file():
    links = re.findall(r"'([^']+)' \| url", PAGE)
    assert links
    for link in links:
        target = REPO / "docs" / link
        assert target.with_suffix(".md").is_file() if link.endswith("/") else target.is_file(), link


def test_the_downloads_are_the_files_that_a_release_makes():
    release = (REPO / ".github/workflows/release.yml").read_text(encoding="utf-8")
    offered = set(re.findall(r"VHI-[\w-]+\.(?:zip|tar\.gz)", PAGE))
    assert offered == set(re.findall(r"artifact: (VHI-\S+)", release))


def test_the_script_only_names_elements_that_the_page_has():
    script = (REPO / "docs/home/home.js").read_text(encoding="utf-8")
    used = set(re.findall(r"(?:\$|write)\('([\w-]+)'", script)) | {"copy", "predicted", "single"}
    assert used <= set(re.findall(r'\bid="([\w-]+)"', PAGE))
