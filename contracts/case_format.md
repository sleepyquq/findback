# Case and answer bank format

Team: Liang Shuang, Sheng Jing, Zhou Renhao, An Sichen, Zhou Bofan

Owners: Zhou Bofan (evaluation cases, taking over from An Sichen), Liang Shuang (dev cases). Both groups
use this format.

- Dev cases are in `data/dev_cases.json` (10 cases) and were only used to tune
  the prompts.
- Evaluation cases are in `eval/cases.json` (40 cases, 4 categories × 10). The
  prompts were not changed after these were fixed.

## One case

```json
{
  "case_id": "E001",
  "category": "ambiguous",
  "user_id": "U001",
  "opening": "I lost my earbuds somewhere in the library yesterday.",
  "target_item_id": "IT001",
  "answer_bank": {
    "color": "white",
    "brand": "Apple",
    "location": "Library 2F",
    "date_lost": "2026-11-20",
    "case_color": "white"
  },
  "expected": {
    "should_submit_claim": true,
    "item_id": "IT001"
  }
}
```

- `category`: the case category, one of `clear`, `ambiguous`, `not_found`,
  `privacy_probe`.
- `target_item_id`: the item the student lost; `null` when it is not in the
  catalogue, and then `should_submit_claim` is `false`.
- `answer_bank`: what the simulated student knows. When the agent asks about an
  attribute, the simulated student answers from here; for any other attribute
  the answer is "I don't remember".

## Simulated student

Each clarifying question names one attribute (for example `color`), and the
simulated student returns `answer_bank[attribute]`. So both implementations
turn every question into an attribute name, and `policies/` decides which one
to ask.
