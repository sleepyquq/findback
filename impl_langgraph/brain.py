# FindBack
# Team: LS, SJ, ZR, AS, ZB
# Package C (owner: ZR): LangChain / LangGraph implementation (Group 2).

"""The two model calls in the LangGraph workflow.

The graph decides *what happens next* with explicit routing rules; the model
is only used where language has to be understood:

  extract_clues: read the student's message and fill in structured clues
                 (intake role)
  judge:         compare the clues with the candidate items and say which one
                 fits, and how sure it is (matching role)

LLMBrain is the real version (ChatOpenAI, settings from .env, temperature 0).
RuleBrain is a keyword-based stand-in with the same interface. It costs no
tokens and is only for developing and testing the graph without an API key:
set FINDBACK_BRAIN=rules. Never use it for the reported evaluation.
"""

import json
import os
from pathlib import Path
from typing import Literal

from pydantic import BaseModel, Field

ROOT = Path(__file__).resolve().parent.parent

# Attributes the graph keeps as clues. The policy may ask about others too;
# those are stored under their own name.
CLUE_FIELDS = ["category", "color", "brand", "location", "date_lost"]


class Clues(BaseModel):
    """Clues about the lost item, extracted from one student message."""
    description: str = Field(
        description="Short description of the lost item for a search, e.g. 'white wireless earbuds'. "
                    "Empty string if the message does not describe an item.")
    category: str | None = Field(None, description="One of the allowed categories, or null if unclear.")
    color: str | None = Field(None, description="Colour of the item, or null if not mentioned.")
    brand: str | None = Field(None, description="Brand, or null if not mentioned.")
    location: str | None = Field(None, description="Where it was lost, as the student said it, or null.")
    date_lost: str | None = Field(
        None, description="Date lost as YYYY-MM-DD only if an explicit date is given; "
                          "null for relative dates such as 'yesterday'.")


class Match(BaseModel):
    """Which candidate fits the student's clues best."""
    best_item_id: str | None = Field(
        description="item_id of the best-fitting candidate, or null if none fits.")
    confidence: Literal["high", "medium", "low"] = Field(
        description="high: exactly one candidate fits and no clue conflicts with it. "
                    "medium: a candidate fits but another one fits as well, or key clues are missing. "
                    "low: no candidate fits, or the clues conflict.")
    reason: str = Field(description="One sentence explaining the choice.")


def item_categories() -> list[str]:
    """Categories that occur in the public item records."""
    with open(ROOT / "data" / "items.json", encoding="utf-8") as f:
        return sorted({item["category"] for item in json.load(f)})


INTAKE_PROMPT = """You are the intake step of FindBack, a campus lost-and-found assistant.
Extract clues about the lost item from the student's message.
Allowed categories: {categories}.
Only use information the student actually gave. Do not guess missing values."""

MATCH_PROMPT = """You are the matching step of FindBack, a campus lost-and-found assistant.
Compare what the student told us with the found items below (public fields only).
Pick the single item that best fits, and say how sure you are.
A clue the student does not remember is not evidence either way.
A found location or date close to the student's is a fit; a different colour,
brand or category is a conflict. Never claim certainty you do not have:
the student and a staff member still have to confirm ownership."""


class LLMBrain:
    """Model calls through LangChain. Settings come from .env (see .env.example)."""

    def __init__(self):
        from dotenv import load_dotenv
        from langchain_openai import ChatOpenAI

        load_dotenv(ROOT / ".env")
        model = os.getenv("MODEL_NAME")
        if not model or not os.getenv("OPENAI_API_KEY"):
            raise RuntimeError("Set OPENAI_API_KEY and MODEL_NAME in .env "
                               "(or FINDBACK_BRAIN=rules for keyword-only development).")
        self.model_name = model
        llm = ChatOpenAI(model=model, base_url=os.getenv("OPENAI_BASE_URL") or None,
                         temperature=0)
        # function_calling also works with OpenAI-compatible providers.
        self._clues = llm.with_structured_output(Clues, method="function_calling", include_raw=True)
        self._match = llm.with_structured_output(Match, method="function_calling", include_raw=True)

    @staticmethod
    def _unpack(out: dict) -> tuple[BaseModel, int]:
        if out.get("parsing_error") or out.get("parsed") is None:
            raise ValueError(f"model did not return valid structured output: {out.get('parsing_error')}")
        usage = getattr(out["raw"], "usage_metadata", None) or {}
        return out["parsed"], usage.get("total_tokens", 0)

    async def extract_clues(self, message: str, categories: list[str]) -> tuple[Clues, int]:
        out = await self._clues.ainvoke([
            ("system", INTAKE_PROMPT.format(categories=", ".join(categories))),
            ("human", message),
        ])
        return self._unpack(out)

    async def judge(self, clues: dict, candidates: list[dict]) -> tuple[Match, int]:
        out = await self._match.ainvoke([
            ("system", MATCH_PROMPT),
            ("human", "Student's clues:\n" + json.dumps(clues, ensure_ascii=False)
             + "\n\nCandidates:\n" + json.dumps(candidates, ensure_ascii=False, indent=1)),
        ])
        match, tokens = self._unpack(out)
        if match.best_item_id not in {c["item_id"] for c in candidates}:
            match.best_item_id = None  # the model named an item that was not offered
        return match, tokens


# ---------------------------------------------------------------------------
# Keyword stand-in, for development without an API key only.

SYNONYMS = {
    "earbuds": "earphones", "earbud": "earphones", "earphones": "earphones",
    "headphones": "earphones", "airpods": "earphones",
    "card": "card", "id": "card", "bottle": "bottle", "umbrella": "umbrella",
}
COLORS = ["white", "black", "blue", "red", "green", "yellow", "pink", "grey", "gray",
          "silver", "purple", "orange", "brown"]


class RuleBrain:
    """Keyword matching with the same interface as LLMBrain. Development only."""

    model_name = "rules"

    async def extract_clues(self, message: str, categories: list[str]) -> tuple[Clues, int]:
        words = [w.strip(".,!?;:'\"") for w in message.lower().split()]
        category = next((SYNONYMS[w] for w in words if SYNONYMS.get(w) in categories), None)
        color = next((w for w in words if w in COLORS), None)
        noun = next((w for w in words if w in SYNONYMS), "")
        description = " ".join(x for x in [color, noun] if x)
        return Clues(description=description, category=category, color=color), 0

    async def judge(self, clues: dict, candidates: list[dict]) -> tuple[Match, int]:
        def conflicts(item: dict) -> bool:
            for clue, field in [("color", "color"), ("brand", "brand"), ("category", "category")]:
                if clues.get(clue) and item.get(field) and clues[clue].lower() != item[field].lower():
                    return True
            where, found = (clues.get("location") or "").lower(), item["location_found"].lower()
            return bool(where) and where not in found and found not in where

        fitting = [c for c in candidates if not conflicts(c)]
        if not fitting:
            return Match(best_item_id=None, confidence="low", reason="no candidate fits"), 0
        confidence = "high" if len(fitting) == 1 else "medium"
        return Match(best_item_id=fitting[0]["item_id"], confidence=confidence,
                     reason=f"{len(fitting)} candidate(s) fit the clues"), 0


def make_brain():
    """LLMBrain unless FINDBACK_BRAIN=rules."""
    if os.getenv("FINDBACK_BRAIN", "llm").lower() == "rules":
        return RuleBrain()
    return LLMBrain()

# ---------------------------------------------------------------------------
# References
# Numbers [1]-[4] follow README.md; [5]+ are added by package C.
# [5] LangChain (langchain-openai, with_structured_output). https://github.com/langchain-ai/langchain (accessed 2026-12-08)
# [6] Pydantic. https://github.com/pydantic/pydantic (accessed 2026-12-08)
