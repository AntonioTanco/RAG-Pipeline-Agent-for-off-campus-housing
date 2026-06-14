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
  chunk_type  : "heading_section" | "heading_section_part" | "intro" | "fallback"

Special handling
────────────────
  • Fordham University pages  – strips site header/footer/nav via precise selectors
  • Fordham Ram article       – SNO WordPress theme; content lives in #sno-story-body-content
                                Root cause of previous 0-chunk bug: [class*="sidebar"] was
                                matching the sno-story-sidebar-mode-single wrapper div and
                                deleting all article content before the walker ran.
  • Oversized chunks          – any chunk over MAX_CHUNK_WORDS is split into numbered parts
                                that each carry the parent heading in metadata.
  • Fallback fixed chunking   – applied per-file when no headings are detected at all.

Usage
─────
  from ingest import process_all
  chunks = process_all("documents/")   # returns list[dict]

  python ingest.py                     # quick self-test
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

# Block-level elements whose full text we collect as prose units
BLOCK_ELEMENTS: frozenset[str] = frozenset(
    {"p", "li", "td", "dd", "dt", "blockquote", "figcaption", "pre", "th"}
)

# Elements always discarded before chunking
DISCARD_TAGS: frozenset[str] = frozenset(
    {"script", "style", "noscript", "svg", "canvas", "iframe", "template"}
)

# Oversized chunk safeguard: split any chunk exceeding this word count
# into numbered parts (planning.md challenge #2/#3).
MAX_CHUNK_WORDS: int = 300

# Fallback chunking: ~200 words per chunk when no headings are found at all
FALLBACK_WORDS_PER_CHUNK: int = 200

# ---------------------------------------------------------------------------
# Boilerplate selectors
# NOTE: avoid [class*="sidebar"] — it is too broad and will match
# SNO theme wrappers like sno-story-sidebar-mode-single that contain
# the actual article content, silently deleting all chunks.
# ---------------------------------------------------------------------------

FORDHAM_BOILERPLATE_SELECTORS: list[str] = [
    "nav",
    "header",
    "footer",
    "aside",
    '[class*="breadcrumb"]',
    '[class*="utility-nav"]',
    '[class*="social-links"]',
    '[id*="sidebar"]',
    '[id*="nav"]',
    '[id*="header"]',
    '[id*="footer"]',
    ".skip-link",
    "#skip-link",
]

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
    # Be specific: match only actual sidebar containers, not wrappers
    # that merely mention "sidebar" in a layout-mode class name.
    ".sidebar",
    "#sidebar",
    '[id="sno-aside"]',
    '[class="sno-story-sidebar"]',
]

# Content selectors in priority order.
# SNO-specific selectors (#sno-story-body-content) placed early so the
# Fordham Ram article is isolated before falling back to body.
CONTENT_SELECTORS: list[str] = [
    "#sno-story-body-content",   # Fordham Ram / SNO theme
    "#sno-main-content",         # Fordham Ram / SNO outer wrapper (fallback)
    "main",
    '[role="main"]',
    "#main-content",
    "#content",
    ".entry-content",
    "article",
    ".page-content",
    ".field-items",              # Drupal (Fordham .edu)
    ".content",
    "body",
]


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------


def _is_fordham_ram(soup: BeautifulSoup) -> bool:
    """Return True when the document originates from thefordhamram.com."""
    checks = [
        soup.find("link", rel="canonical"),
        soup.find("meta", property="og:url"),
        soup.find("meta", attrs={"name": "twitter:url"}),
        soup.find("meta", attrs={"name": "twitter:site"}),
    ]
    for tag in checks:
        if tag is None:
            continue
        for attr in ("href", "content"):
            val = tag.get(attr) or ""
            if "fordhamram" in val:
                return True
    title = soup.find("title")
    if title and "fordham ram" in title.get_text().lower():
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
    """
    Normalise whitespace and strip residual HTML artefacts.

    All newlines are converted to spaces so that stored chunk text
    is a single clean paragraph — no literal \\n characters.
    """
    text = text.replace("\xa0", " ").replace("​", "").replace("­", "")
    text = text.replace("\n", " ").replace("\r", " ")   # flatten to single line
    text = re.sub(r"[ \t]+", " ", text)                 # collapse horizontal whitespace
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
# Content tree walker
# ---------------------------------------------------------------------------


def _iter_content(el: Tag) -> Generator[tuple[bool, str], None, None]:
    """
    Depth-first walk of *el*, yielding ``(is_heading, text)`` pairs.

    • Heading tags (h1–h4)  → ``(True,  heading_text)``
    • Block elements        → ``(False, block_text)``
    • Container tags        → recurse into children
    • Discard tags          → skip silently
    • Bare NavigableStrings → skip (text is captured via parent block elements)
    """
    for child in el.children:
        if isinstance(child, NavigableString):
            continue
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
            if text and len(text) > 5:   # skip bullets / decorative noise
                yield (False, text)
        else:
            yield from _iter_content(child)


# ---------------------------------------------------------------------------
# Chunking logic
# ---------------------------------------------------------------------------


def _split_oversized(
    text: str,
    metadata: dict[str, str],
    max_words: int = MAX_CHUNK_WORDS,
) -> list[dict]:
    """
    Split a single chunk's text into word-count-bounded parts.

    Each part inherits the parent metadata and gets a "(Part N)" suffix
    on its heading so retrieval can still identify the source section.
    """
    words = text.split()
    if len(words) <= max_words:
        return [{"text": text, "metadata": metadata}]

    base_heading = metadata["heading"]
    parts: list[dict] = []
    for i, start in enumerate(range(0, len(words), max_words), start=1):
        batch = words[start : start + max_words]
        parts.append(
            {
                "text": " ".join(batch),
                "metadata": {
                    **metadata,
                    "heading": f"{base_heading} (Part {i})",
                    "chunk_type": "heading_section_part",
                },
            }
        )
    return parts


def _heading_chunk(content_el: Tag, *, file_name: str, url: str) -> list[dict]:
    """
    Split *content_el* into heading-based semantic chunks.

    Every h1–h4 encountered starts a new chunk. Oversized chunks are
    further split by _split_oversized().

    Returns an empty list only if the element has zero extractable text.
    """
    raw_chunks: list[dict] = []
    current_heading: str = ""
    current_texts: list[str] = []
    chunk_type: str = "intro"

    def _flush() -> None:
        body = " ".join(current_texts).strip()
        if not body:
            return
        # Prepend the heading as context so the chunk is self-contained
        full_text = (
            f"[{current_heading}] {body}" if current_heading else body
        )
        raw_chunks.append(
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

    # Enforce the max word-count limit — split anything too large
    final: list[dict] = []
    for chunk in raw_chunks:
        final.extend(_split_oversized(chunk["text"], chunk["metadata"]))
    return final


def _fallback_chunk(
    content_el: Tag,
    *,
    file_name: str,
    url: str,
    words_per_chunk: int = FALLBACK_WORDS_PER_CHUNK,
) -> list[dict]:
    """
    Fixed-size word-count chunking used when no headings are detected at all.

    Implements the fallback described in planning.md challenge #1.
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
    Applies oversized-chunk splitting for pages with dense content under
    a single heading (e.g. Leases and Landlords).
    Falls back to fixed chunking when no headings exist (e.g. Fordham Ram).
    """
    html = html_path.read_text(encoding="utf-8", errors="replace")
    soup = BeautifulSoup(html, "html.parser")

    is_ram = _is_fordham_ram(soup)
    url = _extract_canonical_url(soup) or html_path.stem

    _remove_boilerplate(soup, is_ram=is_ram)
    content_el = _find_main_content(soup)

    chunks = _heading_chunk(content_el, file_name=html_path.name, url=url)

    if not chunks:
        chunks = _fallback_chunk(content_el, file_name=html_path.name, url=url)

    return chunks


def process_all(documents_dir: str | Path = "documents") -> list[dict]:
    """
    Process every .html file in *documents_dir* and return all chunks.

    Raises FileNotFoundError if the directory does not exist.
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
            f"[ingest]  {html_file.name:<50} {len(file_chunks):>3} chunks"
            f"  (strategy: {strategy})"
        )

    print(f"\n[ingest] ✓ {len(all_chunks)} total chunks from {len(html_files)} files")
    return all_chunks


# ---------------------------------------------------------------------------
# Self-test: python ingest.py
# ---------------------------------------------------------------------------

if __name__ == "__main__":
    import json

    chunks = process_all()

    print("\n── Sample chunks ───────────────────────────────────────────")
    for chunk in chunks[:5]:
        word_count = len(chunk["text"].split())
        print(
            f"\n[{chunk['metadata']['chunk_type']}] "
            f"{chunk['metadata']['heading']}  ({word_count} words)"
        )
        print(f"  url: {chunk['metadata']['url']}")
        print(f"  text: {chunk['text'][:200]} …")
