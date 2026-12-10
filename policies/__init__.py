# FindBack
# Team: Liang Shuang, Sheng Jing, Zhou Renhao, An Sichen, Zhou Bofan
# Package D (owner: Zhou Bofan): clarification policies shared by both groups.

"""Shared clarification policies for the FindBack agents.

Both framework implementations call ``next_question`` after a search.

Policies
--------
A: baseline; do not ask a clarification question.
B: ask in a fixed order: color, location, date_lost, brand.
C: adaptively ask the comparable item attribute that best separates the
   remaining candidates (color, brand, then category as a deterministic tie
   breaker).

The two-question limit is shared by both implementations.
"""

from __future__ import annotations

from collections import Counter
from math import log2
from typing import Any

# ---------------------------------------------------------------------------
# Section: Settings

MAX_ROUNDS = 2
FIXED_ORDER = ("color", "location", "date_lost", "brand")
# These fields exist on found-item records and can be compared directly with
# information a student may know about the lost item. A found location/date
# is not necessarily the place/date where the student lost the item, so they
# are deliberately excluded from adaptive candidate splitting.
ADAPTIVE_FIELDS = ("color", "brand", "category")


# ---------------------------------------------------------------------------
# Section: Entropy

def _normalise(value: Any) -> str | None:
    """Return a comparable non-empty string for an item attribute."""
    if value is None:
        return None
    text = str(value).strip().casefold()
    return text or None


def _entropy(candidates: list[dict], attribute: str) -> float | None:
    """Measure how evenly an attribute partitions the current candidates.

    An attribute is useful only if at least two distinct, non-empty values
    are present. Higher entropy means its answers separate the candidate set
    more effectively. The calculation is deterministic and requires no model.
    """
    counts = Counter(
        value for item in candidates
        if (value := _normalise(item.get(attribute))) is not None
    )
    total = sum(counts.values())
    if len(counts) < 2 or total == 0:
        return None
    return -sum((count / total) * log2(count / total) for count in counts.values())


# ---------------------------------------------------------------------------
# Section: Policy choice

def next_question(policy: str, candidates: list[dict], asked: list[str]) -> str | None:
    """Return the next attribute to ask, or ``None`` when the policy stops.

    Args:
        policy: ``"A"``, ``"B"`` or ``"C"``.
        candidates: Public items returned by the latest ``search_items`` call.
        asked: Attributes already asked in this case, in chronological order.

    Policy B may still ask when search returns zero candidates: the answers can
    enrich the next query. Policy C stops when there are fewer than two
    candidates or no comparable attribute can distinguish them.
    """
    if not isinstance(policy, str) or policy.upper() not in {"A", "B", "C"}:
        raise ValueError("policy must be one of 'A', 'B' or 'C'")
    policy = policy.upper()
    asked_set = set(asked or [])

    if policy == "A" or len(asked or []) >= MAX_ROUNDS:
        return None

    if policy == "B":
        return next((field for field in FIXED_ORDER if field not in asked_set), None)

    # Adaptive policy C: ask the field with the greatest information entropy.
    if not isinstance(candidates, list) or len(candidates) < 2:
        return None
    scored = []
    for order, field in enumerate(ADAPTIVE_FIELDS):
        if field in asked_set:
            continue
        score = _entropy(candidates, field)
        if score is not None:
            scored.append((score, -order, field))
    if not scored:
        return None
    return max(scored)[2]

# ---------------------------------------------------------------------------
# References
# Numbers follow README.md.
# [8] C. E. Shannon. A Mathematical Theory of Communication. 1948 (entropy, policy C).
