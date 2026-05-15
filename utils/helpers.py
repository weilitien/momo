"""
utils/helpers.py — Shared utilities for the momo search test suite.
"""

from __future__ import annotations



def any_text_contains(texts: list[str], keyword: str) -> bool:
    """
    Return True if at least one string in `texts` contains `keyword`
    (case-insensitive).  Used to assert search relevance without requiring
    every single result to match — the site may include sponsored or related
    items that don't contain the exact keyword.
    """
    keyword_lower = keyword.lower()
    return any(keyword_lower in t.lower() for t in texts)


def strip_price(raw: str) -> float | None:
    """
    Parse a price string like "$1,299" or "1299" into a float.
    Returns None if parsing fails so callers can skip the assertion gracefully.
    """
    cleaned = raw.replace(",", "").replace("$", "").replace("NT", "").strip()
    try:
        return float(cleaned)
    except ValueError:
        return None
