"""Text utilities for deduplication and near-duplicate detection.

The prototype favours a dependency-light, fully local approach: an exact
``content_hash`` plus a token-shingle Jaccard similarity. This is a clean,
swappable seam — a production system would replace :func:`similarity` with a
vector-embedding cosine similarity (e.g. Voyage AI embeddings) behind the same
interface. See the deployment guide for that recommendation.
"""

from __future__ import annotations

import hashlib
import re

_WORD_RE = re.compile(r"[a-z0-9]+")
# Very common words contribute little to question identity; drop them so the
# similarity signal focuses on substantive terms.
_STOPWORDS = frozenset(
    {
        "the", "a", "an", "of", "to", "in", "is", "are", "and", "or", "for", "on",
        "which", "what", "who", "whom", "that", "this", "these", "those", "with",
        "as", "by", "at", "be", "it", "its", "from", "was", "were", "how", "why",
        "best", "following", "most", "would", "should", "could", "may", "can",
    }
)


def normalize(text: str) -> str:
    """Lowercase and collapse whitespace for stable hashing/comparison."""
    return " ".join(_WORD_RE.findall(text.lower()))


def content_hash(text: str) -> str:
    """Return a SHA-256 hash of the normalized text (exact-duplicate key)."""
    return hashlib.sha256(normalize(text).encode("utf-8")).hexdigest()


def tokens(text: str) -> list[str]:
    """Tokenize into significant lowercase words (stopwords removed)."""
    return [tok for tok in _WORD_RE.findall(text.lower()) if tok not in _STOPWORDS]


def signature(text: str, shingle_size: int = 2) -> list[str]:
    """Build a set of word n-gram shingles used for Jaccard similarity.

    Returns a sorted list (JSON-serialisable) of unique shingles.
    """
    toks = tokens(text)
    if len(toks) < shingle_size:
        return sorted(set(toks))
    shingles = {" ".join(toks[i : i + shingle_size]) for i in range(len(toks) - shingle_size + 1)}
    return sorted(shingles)


def jaccard(sig_a: list[str], sig_b: list[str]) -> float:
    """Compute the Jaccard similarity between two shingle signatures (0..1)."""
    if not sig_a or not sig_b:
        return 0.0
    set_a, set_b = set(sig_a), set(sig_b)
    intersection = len(set_a & set_b)
    union = len(set_a | set_b)
    return intersection / union if union else 0.0


def similarity(text_a: str, text_b: str) -> float:
    """Convenience: similarity between two raw question texts."""
    return jaccard(signature(text_a), signature(text_b))
