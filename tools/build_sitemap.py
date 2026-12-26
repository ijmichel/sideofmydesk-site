#!/usr/bin/env python3
"""Write sitemap.xml from the pages in this repo.

Every folder with an index.html is a page. A page is left out when it says "noindex"
or when it is listed in EXCLUDED. Run it after adding or removing a page:

    python3 tools/build_sitemap.py
"""
from pathlib import Path
from xml.sax.saxutils import escape

BASE_URL = "https://sideofmydesk.com/"
EXCLUDED = {"youtube-uploader"}  # kept for Google's API review, not for visitors


def page_urls(root: Path) -> list[str]:
    """Return the public address of every page visitors should find, home page first."""
    urls = []
    for index in sorted(root.rglob("index.html")):
        folder = index.parent.relative_to(root)
        if folder.parts and (folder.parts[0] in EXCLUDED or folder.parts[0].startswith(".")):
            continue
        if 'content="noindex' in index.read_text(encoding="utf-8"):
            continue
        urls.append(BASE_URL + (f"{folder.as_posix()}/" if folder.parts else ""))
    return sorted(urls)


def render(urls: list[str]) -> str:
    """Return the sitemap document for these addresses."""
    entries = "".join(f"  <url><loc>{escape(url)}</loc></url>\n" for url in urls)
    return ('<?xml version="1.0" encoding="UTF-8"?>\n'
            '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n'
            f"{entries}</urlset>\n")


def main() -> None:
    root = Path(__file__).resolve().parent.parent
    urls = page_urls(root)
    (root / "sitemap.xml").write_text(render(urls), encoding="utf-8")
    print(f"sitemap.xml: {len(urls)} pages")


if __name__ == "__main__":
    main()
