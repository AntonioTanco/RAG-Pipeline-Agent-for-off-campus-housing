"""
ingest.py – Heading-based semantic chunker for Fordham off-campus housing docs.

Reads .html files from the `documents/` directory, strips boilerplate
(nav, header, footer, sidebar, scripts), extracts the main content region,
then splits it into one chunk per heading section.

Chunk metadata schema
─────────────────────
  file_name   : basename of the source .html file
  url         : canonical URL of the page
  source_url  : same as url (kept for downstream compatibility)
  heading     : heading text that opens this chunk ("Introduction" if pre-heading)
  chunk_type  : "heading_section" | "intro" | "fallback"

Special handling
────────────────
  • Fordham University pages   – strips .FordhamNavbar, site header/footer, etc.
  • Fordham Ram article        – WordPress layout; content lives in .entry-content
  • Fallback fixed chunking    – applied per-file when no headings are detected,
                                 per challenge #1 in planning.md

Usage
─────
  from ingest import process_all
  chunks = process_all("documents/")   # returns list[dict]

  # or run as a script for a quick sanity-check:
  python ingest.py

NOTES
_____

Ingestion phase failed to ingest chucks from one article: The Fordham Rams. Only one chuck is being produced
across almost all documents which leads to me to believe larger than normal chucks are being used for embedding which is
resulting in poor outputs.

OUTPUT FROM CONSOLE:

[ingest]  Fordham Off-Campus Housing Guide – The Fordham Ram.html   0 chunks  (strategy: —)
[ingest]  Information and Services for Rose Hill Commuters _ Fordham.html   1 chunks  (strategy: heading_section)
[ingest]  Off-Campus Shuttle Information _ Fordham.html   1 chunks  (strategy: heading_section)
[ingest]  Off-Campus Student Info for RH Commuters _ Fordham.html   1 chunks  (strategy: heading_section)
[ingest]  Rose Hill Campus Commuting Students Association _ Fordham.html   1 chunks  (strategy: heading_section)
[ingest]  Rose Hill Commuter Assistants _ Fordham.html    4 chunks  (strategy: heading_section)
[ingest]  Rose Hill Commuters Info - Leases and Landlords _ Fordham.html   1 chunks  (strategy: heading_section)
[ingest]  Rose Hill Commuters Info - Neighborly Etiquette _ Fordham.html   1 chunks  (strategy: heading_section)
[ingest]  Rose Hill Commuters Info - Off–Campus Housing Tips _ Fordham.html   1 chunks  (strategy: heading_section)
[ingest]  Rose Hill Commuters Info - Renters' Insurance _ Fordham.html   1 chunks  (strategy: heading_section)

TOTAL CHUCKS LOADED: 12 CHUNKS 
"""

from __future__ import annotations

import re
from pathlib import Path
from typing import Generator

from bs4 import BeautifulSoup, NavigableString, Tag

# ---------------------------------------------------------------------------
# Constants
# ---------------------------------------------------------------------------

HEADING_TAGS: frozenset[str] = frozenset({"h1", "h2", "h3", "h4"})

# Block-level elements whose text we collect as prose units
BLOCK_ELEMENTS: frozenset[str] = frozenset(
    {"p", "li", "td", "dd", "dt", "blockquote", "figcaption", "pre", "th"}
)

# Elements always discarded before chunking
DISCARD_TAGS: frozenset[str] = frozenset(
    {"script", "style", "noscript", "svg", "canvas", "iframe", "template"}
)

# Fallback chunking: ~200 words per chunk when no headings are found
FALLBACK_WORDS_PER_CHUNK: int = 200

# CSS selectors for site chrome on Fordham University pages
FORDHAM_BOILERPLATE_SELECTORS: list[str] = [
    "nav",
    "header",
    "footer",
    "aside",
    '[class*="nav"]',
    '[class*="header"]',
    '[class*="footer"]',
    '[class*="sidebar"]',
    '[class*="breadcrumb"]',
    '[class*="utility"]',
    '[class*="social"]',
    '[id*="nav"]',
    '[id*="header"]',
    '[id*="footer"]',
    '[id*="sidebar"]',
    ".skip-link",
    "#skip-link",
]

# CSS selectors for site chrome on The Fordham Ram (WordPress) pages
RAM_BOILERPLATE_SELECTORS: list[str] = [
    "nav",
    "header",
    "footer",
    "aside",
    ".site-header",
    ".site-footer",
    ".navigation",
    ".widget-area",
    ".post-navigation",
    ".comments-area",
    ".related-posts",
    '[class*="sidebar"]',
    '[class*="ad-"]',
    '[class*="advertisement"]',
]

# Main-content selectors tried in priority order
CONTENT_SELECTORS: list[str] = [
    "main",
    '[role="main"]',
    "#main-content",
    "#content",
    ".entry-content",      # WordPress / Fordham Ram
    "article",
    ".page-content",
    ".field-items",        # Drupal (Fordham .edu)
    ".content",
    "body",
]


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------


def _is_fordham_ram(soup: BeautifulSoup) -> bool:
    """Return True when the document originates from thefordhamram.com."""
    for tag_name, attr in [
        ("link", "href"),
        ("meta", "content"),
    ]:
        tag = soup.find(tag_name, rel="canonical") or soup.find(
            "meta", property="og:url"
        )
        if tag and "fordhamram" in (tag.get(attr) or ""):
            return True
    # Also check the <base> tag or just the first canonical link
    canonical = soup.find("link", rel="canonical")
    if canonical and "fordhamram" in (canonical.get("href") or ""):
        return True
    og = soup.find("meta", property="og:url")
    if og and "fordhamram" in (og.get("content") or ""):
        return True
    return False


def _extract_canonical_url(soup: BeautifulSoup) -> str:
    """Return the page's canonical URL, falling back to og:url."""
    canonical = soup.find("link", rel="canonical")
    if canonical and canonical.get("href"):
        return canonical["href"].strip()
    og = soup.find("meta", property="og:url")
    if og and og.get("content"):
        return og["content"].strip()
    return ""


def clean_text(text: str) -> str:
    """Normalise whitespace and strip residual HTML artefacts."""
    text = text.replace("\xa0", " ").replace("​", "").replace("­", "")
    text = re.sub(r"[ \t]+", " ", text)          # collapse horizontal whitespace
    text = re.sub(r"\n{3,}", "\n\n", text)        # at most one blank line
    return text.strip()


def build_metadata(
    *,
    file_name: str,
    url: str,
    heading: str,
    chunk_type: str,
) -> dict[str, str]:
    """Return the standard metadata dict attached to every chunk."""
    return {
        "file_name": file_name,
        "url": url,
        "source_url": url,
        "heading": heading,
        "chunk_type": chunk_type,
    }


# ---------------------------------------------------------------------------
# Boilerplate removal & content extraction
# ---------------------------------------------------------------------------


def _remove_boilerplate(soup: BeautifulSoup, *, is_ram: bool) -> None:
    """Destructively decompose boilerplate nodes from the parse tree."""
    # Always remove invisible / executable elements first
    for tag in soup.find_all(list(DISCARD_TAGS)):
        tag.decompose()

    selectors = RAM_BOILERPLATE_SELECTORS if is_ram else FORDHAM_BOILERPLATE_SELECTORS
    for sel in selectors:
        for node in soup.select(sel):
            node.decompose()


def _find_main_content(soup: BeautifulSoup) -> Tag:
    """Return the best candidate element for the page's main body content."""
    for sel in CONTENT_SELECTORS:
        el = soup.select_one(sel)
        if el:
            return el
    return soup.body or soup  # type: ignore[return-value]


# ---------------------------------------------------------------------------
# Content tree walker (yields heading / text events)
# ---------------------------------------------------------------------------


def _iter_content(
    el: Tag,
) -> Generator[tuple[bool, str], None, None]:
    """
    Depth-first walk of *el*, yielding ``(is_heading, text)`` pairs.

    • Heading tags     → ``(True,  heading_text)``
    • Block elements   → ``(False, block_text)``
    • Container tags   → recurse into children
    • Discard tags     → skip silently
    • Bare text nodes  → skip (rely on block elements to carry prose)
    """
    for child in el.children:
        if isinstance(child, NavigableString):
            continue  # bare text nodes are captured via their parent block
        if not isinstance(child, Tag):
            continue

        if child.name in DISCARD_TAGS:
            continue
        if child.name in HEADING_TAGS:
            text = clean_text(child.get_text(separator=" "))
            if text:
                yield (True, text)
        elif child.name in BLOCK_ELEMENTS:
            text = clean_text(child.get_text(separator=" "))
            if text and len(text) > 5:  # skip noise like "•" or "▸"
                yield (False, text)
        else:
            yield from _iter_content(child)


# ---------------------------------------------------------------------------
# Chunking logic
# ---------------------------------------------------------------------------


def _heading_chunk(
    content_el: Tag,
    *,
    file_name: str,
    url: str,
) -> list[dict]:
    """
    Split *content_el* into heading-based semantic chunks.

    Returns a list of chunks, each with ``text`` and ``metadata`` keys.
    Returns an empty list if no content is found (caller should try fallback).
    """
    chunks: list[dict] = []
    current_heading: str = ""
    current_texts: list[str] = []
    chunk_type: str = "intro"

    def _flush() -> None:
        body = "\n".join(current_texts).strip()
        if not body:
            return
        full_text = f"{current_heading}\n\n{body}" if current_heading else body
        chunks.append(
            {
                "text": full_text,
                "metadata": build_metadata(
                    file_name=file_name,
                    url=url,
                    heading=current_heading or "Introduction",
                    chunk_type=chunk_type,
                ),
            }
        )

    for is_heading, text in _iter_content(content_el):
        if is_heading:
            _flush()
            current_heading = text
            current_texts = []
            chunk_type = "heading_section"
        else:
            current_texts.append(text)

    _flush()
    return chunks


def _fallback_chunk(
    content_el: Tag,
    *,
    file_name: str,
    url: str,
    words_per_chunk: int = FALLBACK_WORDS_PER_CHUNK,
) -> list[dict]:
    """
    Fixed-size word-count chunking used when heading detection yields nothing.

    Implements the fallback described in planning.md challenge #1 (Fordham Ram
    article and any other page without standard heading structure).
    """
    all_text = clean_text(content_el.get_text(separator=" "))
    words = all_text.split()
    if not words:
        return []

    chunks: list[dict] = []
    for i in range(0, len(words), words_per_chunk):
        batch = words[i : i + words_per_chunk]
        part = i // words_per_chunk + 1
        chunks.append(
            {
                "text": " ".join(batch),
                "metadata": build_metadata(
                    file_name=file_name,
                    url=url,
                    heading=f"Section {part}",
                    chunk_type="fallback",
                ),
            }
        )
    return chunks


# ---------------------------------------------------------------------------
# Public API
# ---------------------------------------------------------------------------


def process_file(html_path: Path) -> list[dict]:
    """
    Parse a single .html file and return its chunks.

    Each chunk is ``{"text": str, "metadata": dict}``.
    Falls back to fixed chunking if heading extraction yields nothing
    (e.g. The Fordham Ram article).
    """
    html = html_path.read_text(encoding="utf-8", errors="replace")
    soup = BeautifulSoup(html, "html.parser")

    is_ram = _is_fordham_ram(soup)
    url = _extract_canonical_url(soup) or html_path.stem

    _remove_boilerplate(soup, is_ram=is_ram)
    content_el = _find_main_content(soup)

    chunks = _heading_chunk(content_el, file_name=html_path.name, url=url)

    if not chunks:
        # Challenge #1 from planning.md: no heading structure detected
        chunks = _fallback_chunk(content_el, file_name=html_path.name, url=url)

    return chunks


def process_all(documents_dir: str | Path = "documents") -> list[dict]:
    """
    Process every .html file in *documents_dir* and return all chunks.

    Raises FileNotFoundError if the directory does not exist.
    Prints a one-line summary per file plus a grand total.
    """
    doc_path = Path(documents_dir)
    if not doc_path.is_dir():
        raise FileNotFoundError(
            f"Documents directory not found: {doc_path.resolve()}\n"
            "Run `python download_docs.py` first to fetch the source HTML files."
        )

    html_files = sorted(doc_path.glob("*.html"))
    if not html_files:
        print(f"[ingest] No .html files found in {doc_path}")
        return []

    all_chunks: list[dict] = []
    for html_file in html_files:
        file_chunks = process_file(html_file)
        all_chunks.extend(file_chunks)
        strategy = file_chunks[0]["metadata"]["chunk_type"] if file_chunks else "—"
        print(
            f"[ingest]  {html_file.name:<45} {len(file_chunks):>3} chunks  "
            f"(strategy: {strategy})"
        )

    print(
        f"\n[ingest] ✓ {len(all_chunks)} total chunks "
        f"from {len(html_files)} files"
    )
    return all_chunks


# ---------------------------------------------------------------------------
# Self-test: python ingest.py
# ---------------------------------------------------------------------------

if __name__ == "__main__":
    import json

    chunks = process_all()

    print("\n── Sample chunks ──────────────────────────────────────────")
    for chunk in chunks[:3]:
        print(json.dumps(chunk, indent=2, ensure_ascii=False))
        print()
