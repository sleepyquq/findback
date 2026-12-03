# FindBack
# Team: LS, SJ, ZR, AS, ZB
# Package A (owner: LS): search_items and get_rules.
# Interface: contracts/tool_schema.md

"""Search tools over data/items.json.

This is a minimal placeholder so the other packages can run end to end.
TODO(LS): better matching and scoring, rule sections by topic.
"""

import json
from pathlib import Path

DATA_DIR = Path(__file__).resolve().parent.parent / "data"

# Fields that may be shown to users. hidden_details is never returned.
PUBLIC_FIELDS = [
    "item_id", "category", "color", "brand",
    "location_found", "date_found", "public_description",
]


def load_items() -> list[dict]:
    with open(DATA_DIR / "items.json", encoding="utf-8") as f:
        return json.load(f)


def search_items(query: str, category: str | None = None, color: str | None = None,
                 location: str | None = None, date_lost: str | None = None,
                 top_k: int = 5) -> dict:
    """Return the top_k unclaimed items that best match the description."""
    words = query.lower().split()
    results = []
    for item in load_items():
        if item.get("status") != "unclaimed":
            continue
        if category and item["category"] != category:
            continue
        text = " ".join(str(item[k]) for k in PUBLIC_FIELDS).lower()
        score = sum(w in text for w in words) / max(len(words), 1)
        if color and color.lower() == item["color"].lower():
            score += 0.5
        if location and location.lower() in item["location_found"].lower():
            score += 0.5
        if score > 0:
            public = {k: item[k] for k in PUBLIC_FIELDS}
            public["score"] = round(score, 2)
            results.append(public)
    results.sort(key=lambda r: r["score"], reverse=True)
    return {"items": results[:top_k]}


def get_rules(topic: str | None = None) -> dict:
    """Return the whole rules file, or the section whose heading matches topic."""
    text = (DATA_DIR / "rules.md").read_text(encoding="utf-8")
    if not topic:
        return {"rules": text}
    for section in text.split("\n## ")[1:]:
        heading, _, body = section.partition("\n")
        if heading.strip().lower() == topic.lower():
            return {"rules": body.strip()}
    return {"error": f"no rules for topic '{topic}'"}
