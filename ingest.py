"""
ingest.py – Heading-based semantic chunker for Fordham off-campus housing docs.

Reads .html files from the `documents/` directory, strips boilerplate,
extracts the main content region, then splits it into one chunk per
heading/subheading section with rich metadata.

Chunk metadata schema
─────────────────────
  file_name    : basename of the source .html file
  url          : canonical URL of the page
  source_url   : same as url (downstream compatibility)
  heading      : h1-level heading that scopes this chunk (page-level context)
  subheading   : the specific subsection this chunk belongs to
                 ("" if the chunk sits directly under the h1)
  chunk_type   : "heading_section" | "subheading_section" |
                 "heading_section_part" | "subheading_section_part" |
                 "intro" | "fallback"
  part_number  : "1" for unsplit chunks; "N" when a section is split into parts
  total_parts  : "1" for unsplit chunks; "M" = total parts from that section

Heading detection (three patterns)
───────────────────────────────────
  1. Real heading tags          <h1> … <h4>
  2. Pseudo-subheadings         <p><strong>Text</strong></p>
                                 where <strong> is the sole non-empty child
                                 and the text is ≤ 80 chars
  3. Section-label spans        <span class="body-lead-font">…</span>
                                 (used on Fordham .edu pages for lettered
                                 sections like "B. Leases")

Special handling
────────────────
  • Fordham University pages  – precise boilerplate selectors (no wildcard class)
  • Fordham Ram article       – SNO WordPress theme; content in #sno-story-body-content
  • Oversized sections        – split at MAX_CHUNK_WORDS; part_number/total_parts set
  • Fallback fixed chunking   – applied when no heading structure is found at all

Usage
─────
  from ingest import process_all
  chunks = process_all("documents/")

  python ingest.py          # self-test: prints chunk summaries
"""

from __future__ import annotations

import math
import re
from pathlib import Path
from typing import Generator

from bs4 import BeautifulSoup, NavigableString, Tag

# ---------------------------------------------------------------------------
# Constants
# ---------------------------------------------------------------------------

# Real HTML heading tags — h1 splits the top-level heading,
# h2-h4 split at subheading level.
H1_TAGS: frozenset[str] = frozenset({"h1"})
H2_TAGS: frozenset[str] = frozenset({"h2", "h3", "h4"})
HEADING_TAGS: frozenset[str] = H1_TAGS | H2_TAGS

BLOCK_ELEMENTS: frozenset[str] = frozenset(
    {"p", "li", "td", "dd", "dt", "blockquote", "figcaption", "pre", "th"}
)

DISCARD_TAGS: frozenset[str] = frozenset(
    {"script", "style", "noscript", "svg", "canvas", "iframe", "template"}
)

# Split any chunk exceeding this word count into numbered parts.
MAX_CHUNK_WORDS: int = 300

# Fixed-size fallback word count (used only when no heading structure exists).
FALLBACK_WORDS_PER_CHUNK: int = 200

# CSS class that marks lettered section labels on Fordham .edu pages.
SECTION_LABEL_CLASS: str = "body-lead-font"

# ---------------------------------------------------------------------------
# Boilerplate selectors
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

# NOTE: [class*="sidebar"] intentionally excluded — it matches SNO theme
# wrappers like sno-story-sidebar-mode-single that contain the article body.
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
    ".sidebar",
    "#sidebar",
    '[id="sno-aside"]',
    '[class="sno-story-sidebar"]',
]

CONTENT_SELECTORS: list[str] = [
    "#sno-story-body-content",   # Fordham Ram / SNO theme
    "#sno-main-content",         # Fordham Ram / SNO outer wrapper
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
# Text helpers
# ---------------------------------------------------------------------------


def clean_text(text: str) -> str:
    """Collapse all whitespace (including newlines) into single spaces."""
    text = text.replace("\xa0", " ").replace("​", "").replace("­", "")
    text = re.sub(r"[\n\r]+", " ", text)
    text = re.sub(r"[ \t]+", " ", text)
    return text.strip()


def build_metadata(
    *,
    file_name: str,
    url: str,
    heading: str,
    subheading: str,
    chunk_type: str,
    part_number: int = 1,
    total_parts: int = 1,
) -> dict[str, str | int]:
    """Return the full metadata dict for a chunk."""
    return {
        "file_name": file_name,
        "url": url,
        "source_url": url,
        "heading": heading,
        "subheading": subheading,
        "chunk_type": chunk_type,
        "part_number": str(part_number),
        "total_parts": str(total_parts),
    }


# ---------------------------------------------------------------------------
# Boilerplate removal & content extraction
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
    canonical = soup.find("link", rel="canonical")
    if canonical and canonical.get("href"):
        return canonical["href"].strip()
    og = soup.find("meta", property="og:url")
    if og and og.get("content"):
        return og["content"].strip()
    return ""


def _remove_boilerplate(soup: BeautifulSoup, *, is_ram: bool) -> None:
    for tag in soup.find_all(list(DISCARD_TAGS)):
        tag.decompose()
    selectors = RAM_BOILERPLATE_SELECTORS if is_ram else FORDHAM_BOILERPLATE_SELECTORS
    for sel in selectors:
        for node in soup.select(sel):
            node.decompose()


def _find_main_content(soup: BeautifulSoup) -> Tag:
    for sel in CONTENT_SELECTORS:
        el = soup.select_one(sel)
        if el:
            return el
    return soup.body or soup  # type: ignore[return-value]


# ---------------------------------------------------------------------------
# Content tree walker
# ---------------------------------------------------------------------------

# Event type constants yielded by _iter_content
_EV_H1 = "h1"          # real <h1> tag
_EV_H2 = "h2"          # real <h2>/<h3>/<h4> tag
_EV_SUB = "subheading"  # pseudo-subheading (<p><strong>) or section label (<span.body-lead-font>)
_EV_TEXT = "text"       # prose content


def _is_pseudo_subheading(tag: Tag) -> bool:
    """
    Return True when a <p> tag acts as a subheading.

    Pattern used on Fordham .edu pages:
        <p><strong>1. Things to Remember</strong></p>
        <p><strong>2. Key Items</strong><br> prose…</p>

    Criteria:
      • Tag must be <p>
      • First non-empty child must be <strong>
      • The <strong> text must be ≤ 80 characters (subheadings are short)
    """
    if tag.name != "p":
        return False
    children = [
        c for c in tag.children
        if not (isinstance(c, NavigableString) and not c.strip())
    ]
    if not children:
        return False
    first = children[0]
    if not (isinstance(first, Tag) and first.name == "strong"):
        return False
    strong_text = first.get_text(strip=True)
    return bool(strong_text) and len(strong_text) <= 80


def _is_section_label(tag: Tag) -> bool:
    """
    Return True for <span class="body-lead-font"> section markers.

    Used on Fordham .edu pages for lettered sections:
        <span class="body-lead-font">B. Leases</span>
        <span class="body-lead-font">C. Before You Sign</span>
    """
    return (
        tag.name == "span"
        and SECTION_LABEL_CLASS in (tag.get("class") or [])
    )


def _iter_content(el: Tag) -> Generator[tuple[str, str], None, None]:
    """
    Depth-first walk of *el*, yielding ``(event_type, text)`` pairs.

    Event types
    ───────────
    _EV_H1   : <h1> tag
    _EV_H2   : <h2>/<h3>/<h4> tag
    _EV_SUB  : pseudo-subheading <p><strong> or <span class="body-lead-font">
    _EV_TEXT : all other block-level prose
    """
    for child in el.children:
        if isinstance(child, NavigableString):
            continue
        if not isinstance(child, Tag):
            continue
        if child.name in DISCARD_TAGS:
            continue

        # ── Real heading tags ────────────────────────────────────────────────
        if child.name in H1_TAGS:
            text = clean_text(child.get_text(separator=" "))
            if text:
                yield (_EV_H1, text)

        elif child.name in H2_TAGS:
            text = clean_text(child.get_text(separator=" "))
            if text:
                yield (_EV_H2, text)

        # ── Pseudo-subheading: <p><strong>…</strong></p> ─────────────────────
        elif _is_pseudo_subheading(child):
            # Extract only the <strong> text as the subheading label.
            # Any trailing prose after <br> stays attached in the next TEXT event
            # because we don't yield the full <p> text here.
            strong_text = clean_text(
                child.find("strong").get_text(separator=" ")
            )
            if strong_text:
                yield (_EV_SUB, strong_text)
            # If the <p> also has prose after <strong> (e.g. after a <br>),
            # collect it as a TEXT event so it is not lost.
            remaining = clean_text(
                child.get_text(separator=" ")
            ).removeprefix(strong_text).strip()
            if remaining and len(remaining) > 5:
                yield (_EV_TEXT, remaining)

        # ── Section label: <span class="body-lead-font"> ─────────────────────
        elif _is_section_label(child):
            text = clean_text(child.get_text(separator=" "))
            if text:
                yield (_EV_SUB, text)

        # ── Regular block-level prose ────────────────────────────────────────
        elif child.name in BLOCK_ELEMENTS:
            text = clean_text(child.get_text(separator=" "))
            if text and len(text) > 5:
                yield (_EV_TEXT, text)

        # ── Container — recurse ──────────────────────────────────────────────
        else:
            yield from _iter_content(child)


# ---------------------------------------------------------------------------
# Chunking logic
# ---------------------------------------------------------------------------


def _make_chunks_from_section(
    heading: str,
    subheading: str,
    texts: list[str],
    chunk_type: str,
    *,
    file_name: str,
    url: str,
) -> list[dict]:
    """
    Build one-or-more chunks from a collected section's texts.

    If the combined text exceeds MAX_CHUNK_WORDS, the section is split into
    numbered parts and part_number / total_parts are set in each chunk's
    metadata so the relationship to the original section is preserved.
    """
    body = " ".join(texts).strip()
    if not body:
        return []

    # Prefix with heading context so each chunk is self-contained during retrieval.
    if heading and subheading:
        full_text = f"[{heading} > {subheading}] {body}"
    elif heading:
        full_text = f"[{heading}] {body}"
    else:
        full_text = body

    words = full_text.split()

    if len(words) <= MAX_CHUNK_WORDS:
        return [
            {
                "text": full_text,
                "metadata": build_metadata(
                    file_name=file_name,
                    url=url,
                    heading=heading or "Introduction",
                    subheading=subheading,
                    chunk_type=chunk_type,
                    part_number=1,
                    total_parts=1,
                ),
            }
        ]

    # Split into parts
    total_parts = math.ceil(len(words) / MAX_CHUNK_WORDS)
    part_type = chunk_type + "_part"
    parts: list[dict] = []
    for part_num, start in enumerate(
        range(0, len(words), MAX_CHUNK_WORDS), start=1
    ):
        batch = words[start : start + MAX_CHUNK_WORDS]
        parts.append(
            {
                "text": " ".join(batch),
                "metadata": build_metadata(
                    file_name=file_name,
                    url=url,
                    heading=heading or "Introduction",
                    subheading=subheading,
                    chunk_type=part_type,
                    part_number=part_num,
                    total_parts=total_parts,
                ),
            }
        )
    return parts


def _heading_chunk(content_el: Tag, *, file_name: str, url: str) -> list[dict]:
    """
    Walk *content_el* and emit one chunk per heading/subheading section.

    State machine
    ─────────────
    current_heading   – set by H1 events (page-level context preserved in all chunks)
    current_subheading – set by H2 / SUB events (the specific section)
    current_texts     – prose accumulated since the last heading/subheading event
    """
    chunks: list[dict] = []

    current_heading: str = ""
    current_subheading: str = ""
    current_texts: list[str] = []
    current_type: str = "intro"

    def _flush() -> None:
        new_chunks = _make_chunks_from_section(
            current_heading,
            current_subheading,
            current_texts,
            current_type,
            file_name=file_name,
            url=url,
        )
        chunks.extend(new_chunks)

    for event, text in _iter_content(content_el):
        if event == _EV_H1:
            _flush()
            current_heading = text
            current_subheading = ""
            current_texts = []
            current_type = "heading_section"

        elif event == _EV_H2:
            _flush()
            # Keep current_heading — h2 is a subheading, not a new page section
            current_subheading = text
            current_texts = []
            current_type = "subheading_section"

        elif event == _EV_SUB:
            _flush()
            # Keep current_heading — pseudo-subheadings are nested under h1
            current_subheading = text
            current_texts = []
            current_type = "subheading_section"

        else:  # _EV_TEXT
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
    Fixed-size word-count chunking used when no heading structure exists at all.

    Applies to the Fordham Ram article and any other flat-prose documents.
    """
    all_text = clean_text(content_el.get_text(separator=" "))
    words = all_text.split()
    if not words:
        return []

    total_parts = math.ceil(len(words) / words_per_chunk)
    chunks: list[dict] = []
    for part_num, start in enumerate(
        range(0, len(words), words_per_chunk), start=1
    ):
        batch = words[start : start + words_per_chunk]
        chunks.append(
            {
                "text": " ".join(batch),
                "metadata": build_metadata(
                    file_name=file_name,
                    url=url,
                    heading="Article",
                    subheading=f"Section {part_num}",
                    chunk_type="fallback",
                    part_number=part_num,
                    total_parts=total_parts,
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
    """Process every .html file in *documents_dir* and return all chunks."""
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
    for chunk in chunks[:8]:
        m = chunk["metadata"]
        word_count = len(chunk["text"].split())
        print(
            f"\n[{m['chunk_type']}]  ({word_count} words)"
            f"  part {m['part_number']}/{m['total_parts']}"
        )
        print(f"  heading    : {m['heading']}")
        print(f"  subheading : {m['subheading']}")
        print(f"  url        : {m['url']}")
        print(f"  text       : {chunk['text'][:180]} …")
