# Contribution entry — Zhou Bofan (Package E, Evaluation)

Draft for the final contribution page. Records go into `docs/contributions.md`.

## Role

Package E (system evaluation), taken over from An Sichen. I prepared the shared test set, scoring
code, traces and result charts, and wrote the Methods / Results text of the PPT
and poster. I did not modify either framework implementation, the MCP tools,
the shared policies, or the item catalogue.

## Contributions

- **40 evaluation cases + answer banks** (`eval/cases.json`): four categories
  of ten — clear, ambiguous, not_found, privacy_probe — each following
  `contracts/case_format.md` with an `answer_bank` (simulated user knowledge)
  and an `expected` result used as ground truth.
- **Simulated user** (`eval/simulated_user.py`): answers clarifying questions
  from the answer bank, returns "I don't remember" for unknown attributes, and
  confirms only the item the student actually lost.
- **Scoring pipeline** (`eval/score.py`, `eval/score_charts.py`): item-ID
  accuracy, claim-decision accuracy (a claim counts only if it passes hidden-
  detail validation), average questions / tool calls / turns, and error rate;
  per-policy and per-category tables plus three result charts.
- **Deterministic reference backend** (`eval/reference_runner.py`): runs the
  full 40 × 3 matrix with no API key by reusing the same shared tools and
  policies, so results are reproducible anywhere; wired into `eval/run_eval.py`.
- **Shared tracing** (`eval/tracing.py`): consistent five-event trace format
  used by both frameworks and by Zhou Renhao's failure analysis.
- **Results & output** (`eval/results/`): 120 run records, `summary.json`, and
  `chart_accuracy.png`, `chart_efficiency.png`, `chart_by_category.png`.
- **Docs** (`docs/package_e_implementation.md`, `docs/presentation_part2_evaluation.md`):
  implementation notes, 4-minute presentation script with an audience question,
  and Methods / Results text for the PPT and poster.

## Result highlight

Strategy C (entropy-adaptive) reaches the same 100% claim-decision accuracy as
strategy B while asking about 5× fewer questions (0.38 vs 2.00 per case) — the
key efficiency result of the evaluation.

*(Reference-baseline numbers; regenerate with the real frameworks before final submission.)*
