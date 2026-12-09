# FindBack Package D — Implementation Notes

Owner: Zhou Bofan
Team: Liang Shuang, Sheng Jing, Zhou Renhao, An Sichen, Zhou Bofan
Interface: `contracts/tool_schema.md`

## 1. Clarification policies (`policies/__init__.py`)

Both agent frameworks import the same `policies.next_question` function. The
function signature is unchanged, so both `impl_agents_sdk` and `impl_langgraph`
keep working.

- **A — no clarification:** returns `None` immediately.
- **B — fixed order:** asks `color`, `location`, `date_lost`, then `brand`.
  It may ask even when the current search has no results, because the answer
  can improve the next search query.
- **C — adaptive:** calculates how evenly the current candidates are split by
  `color`, `brand`, and `category`, then asks the field with the greatest
  entropy. Ties use the fixed field order in `ADAPTIVE_FIELDS`. It does not use
  `location_found` or `date_found` as proxies for where/when the student lost
  an item. If fewer than two candidates remain, or no field distinguishes
  them, it stops asking.

All policies share `MAX_ROUNDS = 2`, so a case never asks more than two
clarification questions.

## 2. Case persistence (`save_case` / `load_case`)

State is stored as JSON under `mcp_server/state/` (already ignored by
`.gitignore`):

- `cases.json` stores case records, owner IDs and timestamps.
- `claims.json` stores claim metadata and idempotency keys.

Writes are atomic (temporary file + `os.replace` + `fsync`), so a crash cannot
leave a half-written store. A case can only be read or updated by its owner.
Calling `load_case(user_id)` with no `case_id` returns that user's most
recently updated open case. Set `FINDBACK_STATE_DIR` to a custom directory to
store state elsewhere (used by the tests). The agreed case fields are
retained; obvious direct identifiers such as student-ID fragments, email and
phone fields are filtered from `known_attributes`.

## 3. Claim validation and privacy (`submit_claim`)

`submit_claim` follows `contracts/tool_schema.md`:

1. A claim is not processed until `confirmed=True`.
2. The item must exist in `data/items.json` and have status `unclaimed`.
3. At least one supplied key/value must match a field in that item's
   `hidden_details` (case-insensitive and whitespace-trimmed).
4. A repeated `request_id` for the same user/item returns `duplicate` and the
   original claim ID. Reuse for a different user/item is rejected.
5. Only claim metadata is stored. Verification answers and hidden item fields
   are not saved or returned. A failed verification always returns the same
   generic reason; the tool does not reveal which answer was incorrect.

The item data remains unchanged after submission, because the claim is pending
staff review rather than an approval or final pickup.

## 4. Tests

From the repository root, run:

```bash
python -m unittest discover -s tests -v
```

13 tests cover policies A/B/C, the two-question cap, cross-call save/load,
user isolation, confirmation, item-status and hidden-detail verification,
idempotent resubmission, and privacy filtering. Tests use a temporary
`FINDBACK_STATE_DIR`, so they do not write into the repository's runtime state
directory. All 13 tests pass under Python 3.13.5 using Python 3.11-compatible
syntax.

## 5. Integration note for the implementation groups

The contract requires a hidden-detail verification answer, but the current
LangGraph `submit_claim` call passes `state["clues"]` (public search clues).
The current policy module only asks public search attributes. Consequently,
that integration path may receive `verification failed` until the agent flow
collects a user-provided verification answer (for example, an allowed hidden
attribute key) and includes it in the `verification` object. This is an
integration item for the framework owner (Zhou Renhao); the tool intentionally
does not weaken verification by accepting public colour/brand/location clues
as proof of ownership.
