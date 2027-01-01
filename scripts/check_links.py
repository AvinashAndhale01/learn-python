"""Check that docs.python.org and peps.python.org links in the notes work.

Usage (from the project root):
    uv run python scripts/check_links.py                    # all pages
    uv run python scripts/check_links.py docs/core/x.md     # some pages

For each link it checks that the page loads, that the #anchor exists on it,
and whether the URL redirects (so the link can be updated to the new address).
Fetched pages are cached in .cache/links/.
"""

import hashlib
import re
import sys
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
CACHE = ROOT / ".cache" / "links"
LINK = re.compile(r"https://(?:docs|peps)\.python\.org/[^\s)\"'>]+")


def fetch(url: str) -> tuple[str, str]:
    """Return (final_url, html) for a page, using the cache when possible."""
    CACHE.mkdir(parents=True, exist_ok=True)
    key = hashlib.sha256(url.encode()).hexdigest()[:16]
    body_file, url_file = CACHE / f"{key}.html", CACHE / f"{key}.url"
    if body_file.exists() and url_file.exists():
        return url_file.read_text(encoding="utf-8"), body_file.read_text(encoding="utf-8")
    request = urllib.request.Request(url, headers={"User-Agent": "learn-python-link-check"})
    with urllib.request.urlopen(request, timeout=30) as response:
        final_url, html = response.geturl(), response.read().decode("utf-8", errors="replace")
    body_file.write_text(html, encoding="utf-8")
    url_file.write_text(final_url, encoding="utf-8")
    return final_url, html


def main() -> int:
    pages = [Path(p).resolve() for p in sys.argv[1:]] or sorted((ROOT / "docs").rglob("*.md"))
    links = sorted({m.group(0).rstrip(".,") for page in pages for m in LINK.finditer(page.read_text(encoding="utf-8"))})
    problems = 0
    for link in links:
        page_url, _, anchor = link.partition("#")
        try:
            final_url, html = fetch(page_url)
        except Exception as error:  # report every failure, keep checking
            print(f"FAIL     {link}  ({error})")
            problems += 1
            continue
        if anchor and f'id="{anchor}"' not in html:
            print(f"NO ANCHOR {link}")
            problems += 1
        elif final_url.rstrip("/") != page_url.rstrip("/"):
            print(f"REDIRECT {link} -> {final_url}")
            problems += 1
    print(f"\n{len(links)} links checked, {problems} problem(s)")
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main())
