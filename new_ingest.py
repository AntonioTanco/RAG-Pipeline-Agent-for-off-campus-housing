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

NOTES
_____

This implementation still results in larger than normal chucks for documents like: 'Rose Hill Commuters Info 
- Leases and Landlords'. Documents such as this one feature a nested heading / subheading structure that are
suppose to be chunked accordingly by _iter_content func.

This isn't happening and this is the sample output I'm getting which should have been chunked in multiple parts:

 {'metadata': {'chunk_type': 'heading_section',
               'file_name': 'Rose Hill Commuters Info - Leases and Landlords _ '
                            'Fordham.html',
               'heading': 'Rose Hill Commuters Info - Leases and Landlords',
               'source_url': 'https://www.fordham.edu/student-life/commuter-student-services/rose-hill-commuter-student-services/off-campus-student-info/leases-and-landlords/',
               'url': 'https://www.fordham.edu/student-life/commuter-student-services/rose-hill-commuter-student-services/off-campus-student-info/leases-and-landlords/'},
  'text': 'Rose Hill Commuters Info - Leases and Landlords\n'
          '\n'
          'The written rental agreement specifies all the terms of the '
          'agreement between you and the landlord. For example, it states the '
          'rent, the length of time between rent payments, and the landlord’s '
          'and your obligations. It may also contain clauses on pets, late '
          'fees, and length of notice.\n'
          'The length of time between rent payments is important. It '
          'determines the amount of advance notice that the landlord must give '
          'you before raising the rent, changing other terms of the tenancy, '
          'or lawfully ending the rental agreement. The length of time between '
          'rent payments also determines how much advance notice you must give '
          'to the landlord before you move out of the rental unit.\n'
          '1. Things to Remember\n'
          'A lease states the total number of months that the lease will be in '
          'effect.\n'
          'Most leases are in writing, although oral leases are legal. If the '
          'lease is for more than one year, it must be in writing.\n'
          'It is important to understand that even though the lease requires '
          'the rent to be paid monthly, you are bound by the lease until it '
          'expires.\n'
          'If you have a lease, the landlord cannot raise your rent while the '
          'lease is in effect, unless the lease expressly allows rent '
          'increases.\n'
          'The landlord usually cannot evict you during the period of the '
          'lease, except for reasons such as your damaging the property or '
          'failing to pay rent; however, check for any specific conditions in '
          'the document that may be listed as grounds for eviction.\n'
          'Even if the lease allows rent increases, the lease should specify a '
          'limit on how much and how often the rent can be raised.\n'
          'The disadvantage of a lease is that if you need to move, a lease '
          'may be difficult for you to break, especially if another tenant '
          'cannot be found to take over your lease.\n'
          'Before signing a lease, you may want to talk with a campus '
          'official, attorney, legal aid organization, or housing clinic to '
          'make sure that you understand all of the lease’s terms, your '
          'obligations, and any risks that you may face.\n'
          'There is no “standard rental agreement” or “standard lease.” '
          'Therefore, you must carefully read and understand the entire '
          'document before you sign it.\n'
          'The written rental agreement or lease should contain all of the '
          'promises that the landlord or the landlord’s agent has made to you, '
          'and should not contain anything that contradicts what the landlord '
          'or the agent told you.\n'
          'If the lease or rental agreement refers to another document, such '
          'as “tenant rules and regulations,” make sure you read a copy of it '
          'before you sign the written agreement.\n'
          'Don’t feel rushed into signing.\n'
          'It is important to obtain the signatures of all tenants involved so '
          'that your friends are just as legally bound as you.\n'
          '2. Key Items The written rental agreement or lease should contain '
          'key items, such as the following:\n'
          'The names of the landlord and the tenant\n'
          'The address of the rental unit\n'
          'The amount of the rent\n'
          'When the rent is due, to whom it is to be paid, and where it is to '
          'be paid\n'
          'The amount and purpose of the security deposit\n'
          'The amount of any late charge or returned check fee\n'
          'Whether pets are allowed\n'
          'The length of time guests are allowed to stay in the rental unit '
          'without additional charges\n'
          'The number of people allowed to live in the rental unit\n'
          'Whether attorney’s fees can be collected from the losing party in '
          'the event of a lawsuit between you and the landlord\n'
          'Who is responsible for paying utilities (gas, electric, water, and '
          'trash collection)\n'
          'Who is responsible for taking care of the yard (if there is one)\n'
          'Any promises by the landlord to make repairs, including the date by '
          'which the repairs will be completed\n'
          'The name and address of the authorized manager of the rental '
          'property and an owner (or an agent of the owner) who is authorized '
          'to receive legal notices for the owner. This information can be '
          'posted conspicuously in the building instead of being disclosed in '
          'the rental agreement or lease\n'
          'Whether you can sublet the rental unit\n'
          'The conditions under which the landlord can inspect the unit\n'
          'Whether you must park your car in a certain place\n'
          '1. Rental Application Before renting to you, most landlords will '
          'ask you to fill out a written rental application form. The rental '
          'application is like an application for a job or a credit card. The '
          'landlord may ask you what kind of job you have, your monthly '
          'income, and other information that shows your ability to pay the '
          'rent.\n'
          'A rental application usually asks for the following information:\n'
          'Names, addresses, and telephone numbers of your current and past '
          'employers\n'
          'Names, addresses, and telephone numbers of your current and past '
          'landlords\n'
          'Names, addresses, and telephone numbers of people who can give you '
          'a personal reference\n'
          'Your social security number\n'
          '2. Credit Checks The landlord or the landlord’s agent will probably '
          'use your rental application to check your credit history and past '
          'landlord-tenant relations. The landlord may obtain your credit '
          'report to help him or her decide whether to rent to you. If the '
          'landlord obtains your credit report, the landlord must give you a '
          'copy of the report if you request it.\n'
          '3. Application Screening Fee When you submit a rental application, '
          'the landlord may charge you an application screening fee. Legally, '
          'this fee cannot be more than the landlord’s actual out-of-pocket '
          'costs, and can never be more than $30. The landlord must give you a '
          'receipt that itemizes his or her out-of-pocket expenses in '
          'obtaining and processing the information about you. The landlord '
          'must return to you any unused portion of the fee.\n'
          '4. What is Unlawful Discrimination? It is unlawful for a landlord '
          'to refuse to rent to a tenant or to engage in any other type of '
          'discrimination on the basis of group characteristics specified by '
          'law (such as race or religion) that are not closely related to the '
          'business needs of the landlord. Under California law, it is '
          'unlawful for a landlord, managing agent, real estate broker, or '
          'salesperson to discriminate against a person because of the '
          'person’s race, color, religion, sex, marital status, national '
          'origin, ancestry, familial status, or disability. California law '
          'also prohibits discrimination because of a person’s mental or '
          'physical disability, or because of personal characteristics, such '
          'as a person’s physical appearance or sexual orientation, that are '
          'unrelated to the responsibilities of a tenant.\n'
          '5. Limited Exceptions for Single Rooms & Roommates If the owner of '
          'an owner-occupied, single-family home rents out a single room in '
          'the home to a roomer or a boarder, and there are no other roomers '
          'or boarders living in the household, the owner is not subject to '
          'the restrictions listed under unlawful discrimination. However, the '
          'owner cannot make oral or written statements, or use notices or '
          'advertisements that indicate any preference, limitation, or '
          'discrimination based on race, color, religion, sex, marital status, '
          'national origin, ancestry, familial status, or disability.\n'
          'A person in a single-family dwelling who advertises for a roommate '
          'may express a preference on the basis of gender if the roommate '
          'will share living areas (such as the kitchen, living room, or '
          'bathroom).\n'
          'The landlord may ask you about the number of people who will be '
          'living in the rental unit. However, the practical rule is this: a '
          'landlord can establish reasonable standards for the number of '
          'people per square foot in a rental unit.\n'
          '6. Landlord’s & Tenant’s Duty of Good Faith & Fair Dealing Every '
          'rental agreement and lease requires that the landlord and tenant '
          'deal with each other fairly and in good faith; in other words, you '
          'and the landlord must be honest and reasonable with each other. '
          'This duty of good faith and fair dealing is implied by law in every '
          'rental agreement and every lease, even if it is not expressly '
          'stated.\n'
          '7. How Much Money Can the Landlord Require as Security Deposit? For '
          'rental of an unfurnished rental unit, a landlord may require a '
          'maximum of two month’s rent as a security deposit. For a furnished '
          'rental unit, a landlord may require a maximum of three month’s '
          'rent. The landlord can require the tenant to pay this amount in '
          'addition to the first month’s rent. If the tenant has a lease of '
          'six months or longer the landlord may charge a security deposit of '
          'up to six months’ rent. (If the tenant has a waterbed or has a '
          'lease of six months or longer, the landlord legally may require a '
          'larger deposit. If the tenant has a waterbed, the landlord may '
          'charge an additional deposit equal to one-half month’s rent along '
          'with a reasonable fee to cover administration costs.)\n'
          '8. Pets Before signing a lease, make sure you talk with your '
          'landlord about their pet policy. It is also a good idea to ask '
          'whether an additional security deposit is required for pets.\n'
          "9. Renter's Insurance Renter’s insurance protects tenants against "
          'property losses, such as losses from theft or fire. It also '
          'protects tenants against liability (legal responsibility) for many '
          'claims or lawsuits filed by the landlord or others, alleging that '
          'the tenant has negligently (carelessly) injured another person or '
          'damaged the person’s property.\n'
          'Why You Should Consider It Carelessly causing a fire that destroys '
          'the rental unit or another tenant’s property is just one example of '
          'negligence for which you could be held legally responsible. You '
          'could be required to pay for the losses that the landlord or '
          'another tenant suffers. Renter’s insurance would pay the other '
          'party on your behalf for some or all of these losses. Your landlord '
          'probably has insurance that covers the rental unit or dwelling, but '
          'you shouldn’t assume that the landlord’s insurance would protect '
          'you. If the landlord’s insurance company pays the landlord for a '
          'loss that you cause, the insurance company may then sue you to '
          'recover what it has paid the landlord. (If you use a waterbed, the '
          'landlord can require you to have a waterbed insurance policy to '
          'cover possible property damage.) Make sure that you check with your '
          'parents to find out if you are covered under their homeowners’ '
          'insurance and what the policy covers if something happens in your '
          'rental unit.\n'
          'Adapted from Santa Clara University.'}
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
