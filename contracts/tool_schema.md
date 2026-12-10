# MCP tool interface

Team: Liang Shuang, Sheng Jing, Zhou Renhao, An Sichen, Zhou Bofan

Owners: Liang Shuang (package A), Zhou Bofan (package D).

The parameters and return fields of package A are the same as in the first
version; the search and rules behaviour is fixed as described below. The
fields of package D are unchanged and match `mcp_server/claim_tools.py`. Any
change to a field needs the agreement of both groups.

Every tool returns a JSON object. On an error it returns
`{"error": "<reason>"}` and does not raise.

## 1. search_items (package A)

Finds candidate items in `data/items.json` from a description.

Input:

| Parameter | Type | Required | Notes |
|---|---|---|---|
| `query` | str | yes | The student's free description of the item |
| `category` | str | no | e.g. `earphones`, `card`, `bottle` |
| `color` | str | no | |
| `location` | str | no | Where it was lost |
| `date_lost` | str | no | `YYYY-MM-DD` |
| `top_k` | int | no | Default 5 |

Output:

```json
{"items": [
  {"item_id": "IT001", "category": "earphones", "color": "white",
   "brand": "Apple", "location_found": "Library 2F", "date_found": "2026-11-20",
   "public_description": "White wireless earbuds in a charging case",
   "score": 0.82}
]}
```

Privacy: only public fields are returned, **never `hidden_details`** (those are
for checking a claim).

Behaviour (fixed by package A; the fields above are unchanged):

- Only records with `status == "unclaimed"` are searched. Claimed records never
  appear.
- A `category` that maps to a catalogue category is a hard filter. Synonyms are
  normalised first: `earbuds`, `headphones` and `airpods` all mean
  `earphones`, and `flask` means `bottle`. If it matches no known category,
  this search does not filter by category, so an unknown category cannot
  empty the result.
- `color`, `location` and `date_lost` only change the ranking; they never
  remove a record on their own. A location matches by word containment
  (`library` matches `Library 2F`). `date_lost` is scored only as
  `YYYY-MM-DD`: a record found on that day or up to 14 days later scores
  higher, one found before it scores lower; relative dates such as
  "yesterday" are ignored.
- Without a category word in the query, a colour or a place alone is not a
  match. For example "silver laptop" does not return a silver earphone.
- If no record scores above 0, the result is `{"items": []}`. `top_k` defaults
  to 5 and accepts 1 to 20; outside that range the result is
  `{"error": "..."}`.
- Ties are ordered by `item_id`. No returned object contains `hidden_details`.

## 2. get_rules (package A)

| Parameter | Type | Required | Notes |
|---|---|---|---|
| `topic` | str | no | e.g. `claim`, `privacy`, `pickup`; empty returns all |

Output: `{"rules": "<the matching text from data/rules.md>"}`

Behaviour (fixed by package A):

- The sections are `claim`, `privacy` and `pickup`, case-insensitive.
- Aliases: `claims` → claim, `private` → privacy, `pick-up` / `collection` →
  pickup.
- An empty `topic` or `all` returns the full text.
- An unknown section returns
  `{"error": "no rules for topic '<topic>'. Available topics: claim, privacy, pickup"}`.
- The rules agree with the claim tools' default: a claim is submitted after the
  student confirms and staff review it; the assistant never asks for or repeats
  hidden details in the chat.

## 3. save_case (package D)

Saves the state of a search so that it can be resumed in a later session.

| Parameter | Type | Required | Notes |
|---|---|---|---|
| `user_id` | str | yes | |
| `case` | object | yes | See the case record below |
| `case_id` | str | no | Omit to create a new case |

Case record:

```json
{"description": "white earbuds", "known_attributes": {"color": "white"},
 "candidate_ids": ["IT001", "IT007"], "questions_asked": ["color"],
 "status": "open"}
```

Output: `{"case_id": "C0001"}`

## 4. load_case (package D)

| Parameter | Type | Required | Notes |
|---|---|---|---|
| `user_id` | str | yes | |
| `case_id` | str | no | Omit to get this student's latest open case |

Output: `{"case_id": "C0001", "case": {...}}`; if there is none,
`{"case_id": null}`

## 5. submit_claim (package D)

| Parameter | Type | Required | Notes |
|---|---|---|---|
| `request_id` | str | yes | Idempotency key: repeated submissions with the same request_id count once |
| `user_id` | str | yes | |
| `item_id` | str | yes | |
| `verification` | object | yes | The student's answers to verification questions, e.g. `{"case_color": "black"}` |
| `confirmed` | bool | yes | Whether the student has clearly confirmed the claim |

Output:

```json
{"status": "submitted", "claim_id": "CL0001", "reason": null}
```

`status` values:

- `submitted`: submitted and waiting for staff review
- `needs_confirmation`: `confirmed` is false, nothing is submitted
- `duplicate`: this `request_id` was already submitted; the original
  `claim_id` is returned
- `rejected`: validation failed (no such item, already claimed, missing
  parameter); `reason` says why

Privacy: the result never contains `hidden_details` and never tells the
student which verification answer was wrong.
