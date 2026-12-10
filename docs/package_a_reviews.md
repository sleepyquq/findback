# Package A reviews

Team: Liang Shuang, Sheng Jing, Zhou Renhao, An Sichen, Zhou Bofan

Reviewer: Liang Shuang. The plan asks package A to review package D's claim
tools, and to review package E's evaluation cases.

Checked with:

```bash
python -m unittest tests.test_package_a tests.test_package_d -v
```

33 tests passed on Python 3.12.

## Package D

`policies/next_question` and `mcp_server/claim_tools.py` match
`contracts/tool_schema.md`. I did not change package D's code.

- Policy A asks nothing. Policy B asks colour, place, date, then brand, and
  still asks when the search is empty. Policy C picks the public field with
  the highest entropy among colour, brand and category. Both stop at two
  questions. The signature is the one both implementations call.
- `save_case` / `load_case` write JSON under `mcp_server/state/`, replace the
  file atomically, and only return a case to its owner. An empty `case_id`
  loads that user's latest open case. Student-id, email and phone fields are
  dropped from `known_attributes`.
- `submit_claim` does nothing until `confirmed` is true. The item must exist
  and be unclaimed. The same `request_id` for the same user and item returns
  the original claim. Reuse for someone else is rejected and does not reveal
  the claim id. Stored claims have no verification answers and no
  `hidden_details`.
- The default path submits a confirmed claim for staff review. Hidden-detail
  matching runs only when `FINDBACK_STRICT_VERIFICATION=1`, and a failure
  says `verification failed` without naming the bad field. This matches the
  schema status values. The rules in `data/rules.md` now say the same thing.
  The old draft said a claim needed a verification answer; that sentence is
  gone, because the agents and the simulated user do not know hidden details.

One point for the evaluation cases: policy C cannot ask for the place or the
date. Those are not in its field list, on purpose. A case whose candidates
differ only by place will stay unresolved under policy C, and policy B can
still split it. The dev cases D005–D007 differ by brand and by place, so both
policies can finish.

## Package E

Update: these notes were written before the evaluation was merged. The 40
cases are now in `eval/cases.json`; the not-found cases E021, E022, E025 and
E026 were changed to name objects that are not in the catalogue, and in the
final runs (`eval/report/`) every clear and not-found case is correct under
all three policies.

On `main`, `eval/cases.json` is still the single placeholder E001, a copy of
D001. The 40-case file, the reference runner and the charts are on
`package-e-zhou-bofan` (pull request 10), not merged yet. I ran that runner
against this catalogue. I did not edit the evaluation files.

The 40 cases use the agreed shape. Targets are only IT001 (8), IT002 (8) and
IT003 (4); the other 20 expect no item. IT001–IT003 are still unclaimed and
the public clues on the clear cases match them. `case_color: white` matches
IT001's hidden detail.

What changes once the catalogue has 30 records:

- Policy C still submits the right item on the clear and ambiguous cases,
  because it asks for the brand and that leaves one Apple, Sony or card record.
- Policy A and policy B often refuse to submit the clear Apple cases. Their
  runner submits only when exactly one candidate is left. There are now three
  white earbuds, and policy B asks for the place but the next search drops
  that filter. On the 3-item catalogue the white earbud was unique, so this
  did not show.
- Ten not-found and privacy openings are searched as a colour or a category
  word. A red bottle, a blue umbrella, a yellow umbrella, a silver earphone
  and a purple umbrella now exist, so the runner reports one of those ids
  instead of no item. It still does not submit a claim, because the simulated
  user does not confirm. The openings that name a brown wallet or an orange
  pen still return nothing, because those objects are not stocked.
- A query that is only the word "item" used to be able to crash a caller if
  search treated it as empty. It now returns no records.

The not-found cases should keep naming objects this catalogue does not have,
and the runner should put that object word in the query. Bottles and umbrellas
are in the proposal's scope, so "red water bottle" and "blue umbrella" are no
longer not-found. I left both the cases and the catalogue as they are.

## References

[1] `contracts/tool_schema.md`
[2] `contracts/case_format.md`
