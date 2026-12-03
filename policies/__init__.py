# FindBack
# Team: LS, SJ, ZR, AS, ZB
# Package D (owner: ZB): clarification policies, shared by both implementations.

"""Clarification policies.

Both implementations call next_question() after each search. It returns the
attribute to ask about next, or None to stop asking.

  A: initial search only, never asks
  B: fixed questions in a fixed order
  C: adaptive questions, chosen from the current candidates

At most MAX_ROUNDS questions per case.

This is the hardcoded simple version, so the implementation groups can start
now. TODO(ZB): make C actually adaptive (e.g. ask the attribute that
best splits the remaining candidates), keep the same function signature.
"""

MAX_ROUNDS = 2

FIXED_ORDER = ["color", "location", "date_lost", "brand"]


def next_question(policy: str, candidates: list[dict], asked: list[str]) -> str | None:
    """Return the attribute to ask next, or None to stop.

    policy:     "A", "B" or "C"
    candidates: items returned by the latest search_items call
    asked:      attributes already asked in this case, in order
    """
    if policy == "A" or len(asked) >= MAX_ROUNDS or len(candidates) <= 1:
        return None
    for attribute in FIXED_ORDER:
        if attribute not in asked:
            return attribute
    return None
