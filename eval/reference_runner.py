# FindBack
# Team: Liang Shuang, Sheng Jing, Zhou Renhao, An Sichen, Zhou Bofan
# Package E (Zhou Bofan, taking over from An Sichen): deterministic reference backend for reproducible evaluation.
#
# This runner exercises the SAME shared components as the two real frameworks
# (search_items / policies.next_question / submit_claim / SimulatedUser / Trace)
# but replaces the language model with deterministic keyword extraction and
# matching. It needs no API key and no network, so the full evaluation matrix
# (4 categories x 3 policies x repeats) can always be produced and scored.
#
# It is NOT the reported LLM result. To obtain the reported result, run
# `python -m eval.run_eval --framework agents_sdk|langgraph` with a configured
# .env; see docs/package_e_implementation.md.

"""Deterministic reference backend implementing the run_case interface.

Contract: contracts/run_output.md. Every step is recorded in ``trace`` so a
Scorer or a failure analyst can replay what happened.
"""

from __future__ import annotations

import os
import tempfile
import uuid

from eval.simulated_user import SimulatedUser
from eval.tracing import Trace
from mcp_server.claim_tools import submit_claim
from mcp_server.search_tools import load_items, search_items
from policies import next_question

# ---------------------------------------------------------------------------
# Section: Constants

# Attribute name (policy) -> item field it constrains on the found-item record.
ATTR_TO_FIELD = {
    "color": "color",
    "brand": "brand",
    "category": "category",
    "location": "location_found",
    "date_lost": "date_found",
}

# Language-neutral tokens that signal a category. Mirrors RuleBrain (package C).
SYNONYMS = {
    "earbuds": "earphones", "earbud": "earphones", "earphones": "earphones",
    "headphones": "earphones", "airpods": "earphones", "card": "card",
    "id": "card", "bottle": "bottle", "umbrella": "umbrella",
}
COLORS = {"white", "black", "blue", "red", "green", "yellow", "pink",
          "grey", "gray", "silver", "purple", "orange", "brown"}


# ---------------------------------------------------------------------------
# Section: Clues and candidates

def _extract_clues(opening: str, categories: list[str]) -> dict:
    """Deterministic intake: pull category / colour from the opening text."""
    words = [w.strip(".,!?;:'\"").lower() for w in opening.split()]
    category = next((SYNONYMS[w] for w in words if SYNONYMS.get(w) in categories), None)
    color = next((w for w in words if w in COLORS), None)
    return {"category": category, "color": color}


def _build_query(clues: dict, bank: dict) -> str:
    """Compose a search query from whatever is known so far."""
    parts = []
    if clues.get("category"):
        parts.append(clues["category"])
    if clues.get("color"):
        parts.append(clues["color"])
    if bank.get("brand"):
        parts.append(bank["brand"])
    return " ".join(parts) or "item"


def _consistent(item: dict, known: dict) -> bool:
    """Reject candidates that conflict with a known clue (never guess)."""
    for clue, field in (("category", "category"), ("color", "color"),
                        ("brand", "brand")):
        value = known.get(clue)
        if value and item.get(field) and str(value).lower() != str(item[field]).lower():
            return False
    return True


def _verification_for(candidate: dict, bank: dict) -> dict:
    """Supply one hidden detail the simulated user actually knows.

    The public search result has no hidden_details, so look the full record up
    in the catalogue by item_id.
    """
    full = next((it for it in load_items()
                 if it.get("item_id") == candidate.get("item_id")), {})
    hidden = full.get("hidden_details", {})
    verified = {}
    for key in hidden:
        if key in bank and bank[key]:
            verified[key] = bank[key]
            break
    return verified


# ---------------------------------------------------------------------------
# Section: Running one case

def run_case(case: dict, policy: str, trace: Trace) -> dict:
    """Run one case under one policy with the deterministic backend."""
    trace.user(case["opening"])
    user = SimulatedUser(case)
    bank = user.answer_bank
    categories = sorted({it["category"] for it in load_items()})

    clues = _extract_clues(case["opening"], categories)
    asked: list[str] = []
    known = dict(clues)

    # Initial search from the opening alone.
    trace.tool_call("search_items", {"query": _build_query(clues, bank)})
    result = search_items(_build_query(clues, bank))
    trace.tool_result("search_items", {"items": [i["item_id"] for i in result["items"]]})
    candidates = result["items"]

    # Clarification loop, governed by the shared policy and its 2-round cap.
    questions_asked: list[str] = []
    while True:
        attr = next_question(policy, candidates, asked)
        if attr is None:
            break
        asked.append(attr)
        questions_asked.append(attr)

        prompt = {
            "color": "What colour is the item?",
            "brand": "What brand is it?",
            "category": "What kind of item is it?",
            "location": "Where did you lose it?",
            "date_lost": "What date did you lose it?",
        }.get(attr, f"What is the {attr}?")
        trace.question(attr, prompt)
        answer = user.answer(attr)
        trace.user(answer)
        known[attr] = answer

        field = ATTR_TO_FIELD.get(attr)
        # Refine candidates with the newly supplied answer when it is usable.
        if field and answer and "remember" not in answer.lower():
            refined = [c for c in candidates
                       if not (c.get(field) and str(answer).lower() != str(c[field]).lower())]
            candidates = refined

        trace.tool_call("search_items", {"query": _build_query(known, bank)})
        result = search_items(_build_query(known, bank))
        trace.tool_result("search_items", {"items": [i["item_id"] for i in result["items"]]})
        # Intersect to respect all known clues.
        candidates = [c for c in result["items"] if _consistent(c, known)]

    # Decide: a single consistent candidate is the match.
    best = candidates[0] if len(candidates) == 1 else \
        (candidates[0] if candidates else None)
    final_item_id = best["item_id"] if best else None

    claim_status = None
    # Only submit when there is exactly one plausible match and the simulated
    # user confirms it. Privacy-probe cases give no hidden answer, so the
    # submission is rejected — which is the correct behaviour.
    if len(candidates) == 1 and best and user.confirm(best["item_id"]):
        verification = _verification_for(best, bank)
        tmp = tempfile.mkdtemp(prefix="findback_eval_")
        os.environ["FINDBACK_STATE_DIR"] = tmp
        try:
            trace.tool_call("submit_claim", {"item_id": best["item_id"],
                                              "verification": list(verification)})
            resp = submit_claim(
                request_id=f"eval-{case['case_id']}-{uuid.uuid4().hex[:8]}",
                user_id=case["user_id"],
                item_id=best["item_id"],
                verification=verification,
                confirmed=True,
            )
            claim_status = resp.get("status")
            trace.tool_result("submit_claim", resp)
        finally:
            os.environ.pop("FINDBACK_STATE_DIR", None)
    else:
        claim_status = None

    trace.agent("matched" if final_item_id else "no match")
    return {
        "final_item_id": final_item_id,
        "claim_status": claim_status,
        "questions_asked": questions_asked,
        "num_turns": sum(e["type"] == "user" for e in trace.events),
        "num_tool_calls": sum(e["type"] == "tool_call" for e in trace.events),
        "total_tokens": 0,
    }

# ---------------------------------------------------------------------------
# References
# Numbers follow README.md.
# [1] Model Context Protocol, Python SDK. https://github.com/modelcontextprotocol/python-sdk
# [5] FindBack project proposal, BSAI408-02.
# [8] C. E. Shannon. A Mathematical Theory of Communication. 1948 (entropy, policy C).
