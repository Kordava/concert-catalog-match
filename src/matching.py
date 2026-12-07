"""Reconcile concert titles with a score catalog using a one-edit budget."""

from collections import Counter
from dataclasses import dataclass
import unicodedata


@dataclass(frozen=True)
class Title:
    """Store the normalized forms used to compare one title."""

    words: Counter[str]
    word_count: int
    joined: str

    @classmethod
    def parse(cls, raw: object) -> "Title":
        """Normalize case, Unicode composition, and whitespace in a title."""
        if not isinstance(raw, str):
            raise ValueError("each title must be a nonempty string")
        words = unicodedata.normalize("NFC", raw.casefold()).split()
        if not words:
            raise ValueError("each title must be a nonempty string")
        return cls(Counter(words), len(words), "".join(words))


def edit_cost(left: str, right: str) -> int | None:
    """Return zero or one when two strings are within one edit."""
    if len(left) > len(right):
        left, right = right, left
    length_difference = len(right) - len(left)
    if length_difference > 1:
        return None
    for index, (first, second) in enumerate(zip(left, right)):
        if first != second:
            left_suffix = index if length_difference else index + 1
            if left[left_suffix:] == right[index + 1:]:
                return 1
            return None
    return length_difference


def match_cost(query: Title, candidate: Title) -> int | None:
    """Compare joined forms or consume each word occurrence at most once."""
    if query.word_count != candidate.word_count:
        return edit_cost(query.joined, candidate.joined)

    unmatched_query = query.words - candidate.words
    count = unmatched_query.total()
    if count == 0:
        return 0
    if count != 1:
        return None

    unmatched_candidate = candidate.words - query.words
    return edit_cost(next(iter(unmatched_query)), next(iter(unmatched_candidate)))


def reconcile(document: object) -> list[dict]:
    """Return the best candidate IDs for every program title in input order."""
    if not isinstance(document, dict):
        raise ValueError("input must be an object with catalog and program lists")
    catalog = document.get("catalog")
    program = document.get("program")
    if not isinstance(catalog, list) or not isinstance(program, list):
        raise ValueError("input must have catalog and program lists")

    scores: dict[str, Title] = {}
    for entry in catalog:
        if not isinstance(entry, dict):
            raise ValueError("each catalog entry must have an ID and a title")
        key = entry.get("id")
        if not isinstance(key, str) or not key.strip():
            raise ValueError("each catalog ID must be a nonempty string")
        if key in scores:
            raise ValueError(f"duplicate catalog ID: {key}")
        scores[key] = Title.parse(entry.get("title"))

    results = []
    for raw in program:
        query = Title.parse(raw)
        best_cost = 2
        candidates = []
        for key, title in scores.items():
            cost = match_cost(query, title)
            if cost is None or cost > best_cost:
                continue
            if cost < best_cost:
                best_cost = cost
                candidates.clear()
            candidates.append(key)
        status = {0: "unmatched", 1: "matched"}.get(len(candidates), "review")
        results.append({"title": raw, "status": status, "candidates": sorted(candidates)})
    return results
