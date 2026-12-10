# FindBack: A Campus Lost-and-Found Matching and Claim Review Assistant
# Team: Liang Shuang, Sheng Jing, Zhou Renhao, An Sichen, Zhou Bofan
# Package A (owner: Liang Shuang): search_items and get_rules.
# Interface: contracts/tool_schema.md

"""Search public found-item records and return the lost-and-found rules.

Section: Public records
    Which fields may leave this module, and which must not.
Section: Normalisation
    Tokens, category synonyms, colours and dates.
Section: Scoring
    Rank one unclaimed record against a query. Structured clues are soft,
    except a recognised category, which filters.
Section: search_items
    The MCP tool. JSON in, JSON out, no exceptions for bad arguments.
Section: get_rules
    One rules section, or the whole file.
Section: Demo
    The earbuds example used in the presentation, with no model call.
"""

from __future__ import annotations

import json
import re
from datetime import datetime
from pathlib import Path

DATA_DIR = Path(__file__).resolve().parent.parent / "data"

# Fields that may be shown to users. hidden_details is never copied across.
PUBLIC_FIELDS = [
    "item_id", "category", "color", "brand",
    "location_found", "date_found", "public_description",
]

# A recognised category is a hard filter: the agents pass one of the labels
# stored on the records. Words below are how a student says that label.
CATEGORY_SYNONYMS = {
    "earbud": "earphones",
    "earbuds": "earphones",
    "earphone": "earphones",
    "earphones": "earphones",
    "headphone": "earphones",
    "headphones": "earphones",
    "airpod": "earphones",
    "airpods": "earphones",
    "bottle": "bottle",
    "bottles": "bottle",
    "flask": "bottle",
    "umbrella": "umbrella",
    "umbrellas": "umbrella",
    "card": "card",
    "cards": "card",
    "id": "card",
}

COLOR_WORDS = {
    "white", "black", "blue", "red", "green", "yellow", "pink", "grey", "gray",
    "silver", "purple", "orange", "brown", "clear", "transparent", "gold",
}

# Words that describe the conversation rather than the object. Dropping them
# stops "lost" and "somewhere" from having to occur on a record.
STOPWORDS = {
    "i", "me", "my", "mine", "a", "an", "the", "of", "on", "in", "at", "to",
    "for", "and", "or", "lost", "lose", "find", "found", "somewhere", "please",
    "help", "campus", "yesterday", "today", "item", "items", "near", "around",
    "was", "were", "is", "it", "its", "with", "from", "that", "this", "show",
    "tell", "what", "where", "when", "who", "how", "can", "you", "your",
}

# get_rules topic, after punctuation is removed, -> section heading.
TOPIC_ALIASES = {
    "claim": "claim",
    "claims": "claim",
    "claiming": "claim",
    "privacy": "privacy",
    "private": "privacy",
    "confidential": "privacy",
    "pickup": "pickup",
    "collection": "pickup",
    "collect": "pickup",
    "all": "",
    "any": "",
}

TOP_K_MIN = 1
TOP_K_MAX = 20
DATE_WINDOW_DAYS = 14

_TOKEN_RE = re.compile(r"[a-z0-9]+")
_HEADING_RE = re.compile(r"\n(?=## )")


# ---------------------------------------------------------------------------
# Section: Normalisation


def _tokens(text: str) -> list[str]:
    """Lowercase words and numbers, with conversation words removed."""
    return [tok for tok in _TOKEN_RE.findall(text.casefold()) if tok not in STOPWORDS]


def _norm_color(value: str | None) -> str:
    """One spelling for grey/gray. Empty stays empty."""
    color = (value or "").strip().casefold()
    if color == "grey":
        return "gray"
    return color


def _parse_date(value: str | None):
    """YYYY-MM-DD, or None when the student said 'yesterday' or left it blank."""
    if not isinstance(value, str):
        return None
    try:
        return datetime.strptime(value.strip(), "%Y-%m-%d").date()
    except ValueError:
        return None


def _canonical_category(value: str | None, known: set[str]) -> str | None:
    """Map a category argument onto a label that exists in the catalogue.

    Unknown labels return None. The caller then does not apply a hard filter,
    so one bad word cannot wipe out an otherwise usable query.
    """
    if not isinstance(value, str) or not value.strip():
        return None
    token = _TOKEN_RE.findall(value.casefold())
    if not token:
        return None
    word = token[0]
    mapped = CATEGORY_SYNONYMS.get(word, word)
    if mapped in known:
        return mapped
    if word.endswith("s") and word[:-1] in known:
        return word[:-1]
    return None


def _category_hints(query_tokens: list[str]) -> set[str]:
    """Categories the query words themselves name, such as earbuds -> earphones."""
    return {CATEGORY_SYNONYMS[tok] for tok in query_tokens if tok in CATEGORY_SYNONYMS}


# ---------------------------------------------------------------------------
# Section: Scoring


def _public_copy(item: dict, score: float) -> dict:
    """The JSON object search is allowed to return."""
    public = {key: item.get(key, "") for key in PUBLIC_FIELDS}
    public["score"] = round(score, 2)
    return public


def _content_supports(item: dict, query_tokens: list[str], hints: set[str],
                      category_filter: str | None) -> bool:
    """True when the query is about this record, not only a shared colour or place.

    A category word ("bottle", "earbuds") keeps every record of that category,
    and the score then orders them. A query with no category word, such as
    "silver laptop", must hit the description, the brand or the category.
    Colour and place alone are not enough, or a silver earphone would answer
    a laptop query.
    """
    if hints and item.get("category") not in hints:
        return False
    if hints or category_filter:
        return True
    content = [tok for tok in query_tokens if tok not in COLOR_WORDS and not tok.isdigit()]
    if not content:
        return True
    blob = set(_tokens(str(item.get("public_description", ""))))
    blob.update(_tokens(str(item.get("brand", ""))))
    blob.add(str(item.get("category", "")).casefold())
    return any(tok in blob for tok in content)


def _score_item(item: dict, query_tokens: list[str], category: str | None,
                color: str | None, location: str | None, lost) -> float:
    """Higher means the public record agrees with more of the student's clues.

    Colour, place and date change the rank. They do not delete a record:
    a nearby place or a close date is not a conflict, and the agent decides
    that later. A category that we recognised is applied before this function.
    """
    score = 0.0
    description = set(_tokens(str(item.get("public_description", ""))))
    brand = set(_tokens(str(item.get("brand", ""))))
    place = set(_tokens(str(item.get("location_found", ""))))
    item_category = str(item.get("category", "")).casefold()
    item_color = _norm_color(str(item.get("color", "")))

    for tok in query_tokens:
        if tok in description:
            score += 1.4
        if tok in brand:
            score += 1.2
        if tok == item_color:
            score += 1.0
        if tok in place:
            score += 0.9
        if CATEGORY_SYNONYMS.get(tok) == item_category or tok == item_category:
            score += 1.0

    if category and category == item_category:
        score += 1.6

    if color:
        if _norm_color(color) == item_color:
            score += 1.5
        else:
            score -= 0.5

    if location:
        wanted = _tokens(location)
        if wanted and set(wanted) <= place:
            score += 1.3
        elif wanted and set(wanted) & place:
            score += 0.4 * len(set(wanted) & place)
        else:
            raw_query = location.casefold().strip()
            raw_place = str(item.get("location_found", "")).casefold()
            if raw_query and (raw_query in raw_place or raw_place in raw_query):
                score += 1.3
            elif wanted:
                score -= 0.2

    if lost is not None:
        found = _parse_date(item.get("date_found"))
        if found is not None:
            delta = (found - lost).days
            if delta == 0:
                score += 0.8
            elif 1 <= delta <= 7:
                score += 0.5
            elif 8 <= delta <= DATE_WINDOW_DAYS:
                score += 0.2
            elif delta < 0:
                # Found before the student says they lost it: possible, but weaker.
                score -= 0.7

    return score


# ---------------------------------------------------------------------------
# Section: search_items


def load_items() -> list[dict]:
    """The catalogue as stored. Callers that show records to a student must filter."""
    with open(DATA_DIR / "items.json", encoding="utf-8") as handle:
        payload = json.load(handle)
    if not isinstance(payload, list):
        raise TypeError("items.json must be a list")
    return payload


def search_items(query: str, category: str | None = None, color: str | None = None,
                 location: str | None = None, date_lost: str | None = None,
                 top_k: int = 5) -> dict:
    """Return the top_k unclaimed items that best match the description.

    The result is `{"items": [...]}` with public fields and a score, or
    `{"error": "..."}`. `hidden_details` is never included. Claimed records
    are skipped. See contracts/tool_schema.md for the arguments.
    """
    if not isinstance(query, str):
        return {"error": "query must be a string"}
    if isinstance(top_k, bool) or not isinstance(top_k, int) or not TOP_K_MIN <= top_k <= TOP_K_MAX:
        return {"error": f"top_k must be an integer from {TOP_K_MIN} to {TOP_K_MAX}"}

    query_tokens = _tokens(query)
    try:
        catalogue = load_items()
    except (OSError, json.JSONDecodeError, TypeError):
        return {"error": "item catalogue is unavailable"}

    known = {str(item.get("category", "")).casefold() for item in catalogue}
    category_filter = _canonical_category(category, known)
    # A blank query with no structured clue is an error. A query that is only
    # conversation words ("item", "lost") simply matches nothing.
    if not query.strip() and category_filter is None and not any((color, location, date_lost)):
        return {"error": "query is empty"}
    if not query_tokens and category_filter is None and not any((color, location, date_lost)):
        return {"items": []}

    hints = _category_hints(query_tokens)
    lost = _parse_date(date_lost)
    ranked = []
    for item in catalogue:
        if item.get("status") != "unclaimed":
            continue
        if category_filter and str(item.get("category", "")).casefold() != category_filter:
            continue
        if not _content_supports(item, query_tokens, hints, category_filter):
            continue
        score = _score_item(item, query_tokens, category_filter, color, location, lost)
        if score > 0:
            ranked.append((score, str(item.get("item_id", "")), item))

    ranked.sort(key=lambda row: (-row[0], row[1]))
    return {"items": [_public_copy(item, score) for score, _, item in ranked[:top_k]]}


# ---------------------------------------------------------------------------
# Section: get_rules


def _rule_sections(text: str) -> dict[str, str]:
    """Map a heading to the section, including the `##` line."""
    sections = {}
    for part in _HEADING_RE.split(text):
        part = part.strip()
        if not part.startswith("## "):
            continue
        heading = part.splitlines()[0][3:].strip().casefold()
        sections[heading] = part
    return sections


def get_rules(topic: str | None = None) -> dict:
    """Return the whole rules file, or the section whose heading matches topic.

    Matching ignores case and a few aliases (`claims`, `private`, `collection`).
    An empty topic returns the whole file. An unknown topic returns an error
    and does not raise.
    """
    if topic is not None and not isinstance(topic, str):
        return {"error": "topic must be a string"}
    try:
        text = (DATA_DIR / "rules.md").read_text(encoding="utf-8").strip()
    except OSError:
        return {"error": "rules are unavailable"}

    sections = _rule_sections(text)
    if topic is None or not topic.strip():
        return {"rules": text}

    key = re.sub(r"[^a-z]+", "", topic.casefold())
    if not key or key in {"all", "any"}:
        return {"rules": text}
    heading = TOPIC_ALIASES.get(key, key)
    if heading in sections:
        return {"rules": sections[heading]}
    available = ", ".join(sorted(sections))
    return {"error": f"no rules for topic '{topic}'. Available topics: {available}"}


# ---------------------------------------------------------------------------
# Section: Demo
#
# Presentation example: three white earbuds, then the brand selects one.
# Run from the repository root:  python -m mcp_server.search_tools


def earbuds_demo() -> str:
    """The presentation example, as text. No model and no API key."""
    first = search_items("white earbuds", top_k=3)
    second = search_items("white Apple earbuds", color="white", top_k=3)
    rules = get_rules("privacy")
    lines = [
        "Student: I lost my white earbuds.",
        "search_items(query='white earbuds', top_k=3)",
    ]
    for item in first.get("items", []):
        lines.append(
            f"  {item['item_id']}  {item['score']:.2f}  {item['color']} {item['brand']}"
            f"  {item['location_found']}  {item['public_description']}"
        )
    lines += [
        "",
        "Student: The brand is Apple.",
        "search_items(query='white Apple earbuds', color='white', top_k=3)",
    ]
    for item in second.get("items", []):
        lines.append(
            f"  {item['item_id']}  {item['score']:.2f}  {item['color']} {item['brand']}"
            f"  {item['location_found']}"
        )
    leaked = "hidden_details" in json.dumps(first) or "hidden_details" in json.dumps(second)
    lines += [
        "",
        f"hidden_details in either result: {leaked}",
        "privacy rule:",
        rules.get("rules", rules.get("error", "")),
    ]
    return "\n".join(lines)


if __name__ == "__main__":
    print(earbuds_demo())


# ---------------------------------------------------------------------------
# References
# [1] Model Context Protocol, Python SDK. https://github.com/modelcontextprotocol/python-sdk
# The ranking itself is the Package A rule: filter a recognised category and
# claimed records, then score public text. Colour, place and date only rerank.
