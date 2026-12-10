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

`eval/cases.json` has one record, E001. It is D001 with another case id and
user id: the same opening, the same target IT001, and the same answer bank.
IT001 exists, is unclaimed, and the public clues match. `case_color: white`
matches that record's hidden detail. The shape matches `contracts/case_format.md`.

It is not a held-out evaluation set. The file needs 40 cases, ten each of
clear, ambiguous, no match, and conflicting clues, with openings that are not
copies of D001–D010. I did not add them. That file belongs to package E, and
the result slides should be filled from those runs rather than from the
ten development cases.

When those cases are written, the target has to be an unclaimed id. For an
ambiguous case that both policies should solve, the candidates need to differ
on a field policy C can ask (colour, brand, category) and on a field policy B
will reach in two questions (colour, then place).

## References

[1] `contracts/tool_schema.md`
[2] `contracts/case_format.md`
