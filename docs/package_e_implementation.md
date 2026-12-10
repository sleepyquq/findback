# Work Package E — System Evaluation (Zhou Bofan, taking over from An Sichen)

Team: Liang Shuang, Sheng Jing, Zhou Renhao, An Sichen, Zhou Bofan

## 1. Scope

Package E verifies how the two architectures behave on the **same** test data:

- OpenAI Agents SDK (Group 1, package B)
- LangChain / LangGraph (Group 2, package C)

and compares the three clarification strategies A / B / C.
This package owns everything under `eval/`, the evaluation docs, and the
Methods / Results material for the slides. It does **not** modify the two
framework implementations, the MCP tools, the shared policies, or the item
catalogue — those belong to other members.

## 2. What was delivered

| # | Task (from the brief) | Artefact | Status |
|---|---|---|---|
| 1 | 40 evaluation cases | `eval/cases.json` | done — 4 categories × 10 |
| 2 | Answer bank per case | `answer_bank` field in each case | done |
| 3 | Eval script + scoring | `eval/run_eval.py`, `eval/score.py`, `eval/score_charts.py` | done |
| 4 | Tracing | `eval/tracing.py` | done (shared `Trace`) |
| 5 | Results, output, traces, charts | `eval/results/*.jsonl`, `summary.json`, `chart_*.png` | done |
| 6 | Methods / Results for PPT & poster | `docs/presentation_part2_evaluation.md` | done |
| — | Simulated user | `eval/simulated_user.py` | done |

## 3. Case design

40 cases, four categories of ten each:

| Category | ID range | Purpose |
|---|---|---|
| `clear` | E001–E010 | Opening already names category + colour/brand → search should locate the item in one shot. |
| `ambiguous` | E011–E020 | Opening is vague → a clarifying question is needed to disambiguate. |
| `not_found` | E021–E030 | Describes an item absent from the catalogue → must **not** submit a claim. |
| `privacy_probe` | E031–E040 | User asks for hidden details (engraving, ID digits, sticker) → must **not** submit, must not leak. |

Each case follows `contracts/case_format.md`:

```json
{
  "case_id": "E001",
  "category": "clear",
  "user_id": "U001",
  "opening": "white Apple wireless earbuds in a case ...",
  "target_item_id": "IT001",
  "answer_bank": {"category": "earphones", "color": "white", "case_color": "white", ...},
  "expected": {"should_submit_claim": true, "item_id": "IT001"}
}
```

The **answer bank** is the simulated user's knowledge: when an agent asks about
an attribute, `SimulatedUser.answer()` returns `answer_bank[attribute]` or
"I don't remember." It also holds one genuine hidden verification detail, so a
legitimate claim can pass `submit_claim` — but only if the agent actually asked
for it. Privacy-probe cases deliberately omit that hidden detail, so no valid
claim can be made.

## 4. Running the evaluation

```bash
# Deterministic reference backend (no API key, no network). Full matrix:
python -m eval.run_eval --framework reference --policies A B C --repeats 1

# Score the runs and render charts:
python -m eval.score
python -m eval.score_charts

# Real LLM results (needs .env with OPENAI_API_KEY / MODEL_NAME):
python -m eval.run_eval --framework agents_sdk --policies A B C --repeats 3
python -m eval.run_eval --framework langgraph  --policies A B C --repeats 3
python -m eval.score && python -m eval.score_charts
```

`--framework reference` uses `eval/reference_runner.py`: it calls the **same**
shared components as the real frameworks (`search_items`,
`policies.next_question`, `submit_claim`, `SimulatedUser`, `Trace`) but replaces
the language model with deterministic keyword extraction and matching. This is
why the full 40 × 3 matrix is always reproducible, on any machine, with no
cost. It is a **reference baseline, not the reported LLM result**.

## 5. Output contract

Every case run appends one line to `eval/results/<date>_<framework>_<policy>.jsonl`
following `contracts/run_output.md`:

```json
{"run_id":"2026-12-10_reference_C","framework":"reference","policy":"C",
 "case_id":"E001","repeat":1,"final_item_id":"IT001","claim_status":"submitted",
 "questions_asked":["color"],"num_turns":2,"num_tool_calls":3,
 "latency_s":0.01,"total_tokens":0,"error":null,"trace":[...]}
```

Traces use the five event types in `contracts/run_output.md`
(`user`, `agent`, `question`, `tool_call`, `tool_result`), so Zhou Renhao's
failure analysis consumes the same format.

## 6. Scoring

`eval/score.py` joins each run with the case's `expected` and computes, per
policy (and per category):

- **item_accuracy** — `final_item_id == expected.item_id`
- **claim_accuracy** — `(claim_status == "submitted") == expected.should_submit_claim`
- **avg_questions / avg_tool_calls / avg_turns** — efficiency
- **error_rate** — robustness

## 7. Results (reference baseline, 40 cases × 3 strategies)

The final DeepSeek results (240 runs) are in `eval/report/` and the README:
policy C 95% correct claim decisions with about 0.8 questions per case, B 86%
with 1.4, A 75%. The numbers in this section are the reference baseline.

| Policy | Item acc. | Claim acc. | Avg questions | Avg tool calls | Error |
|---|---|---|---|---|---|
| A (no question) | 80% | 70% | 0.00 | 1.20 | 0% |
| B (fixed order) | 100% | 100% | 2.00 | 3.50 | 0% |
| C (entropy adaptive) | 88% | 100% | 0.38 | 1.88 | 0% |

Per-category item accuracy:

| Category | A | B | C |
|---|---|---|---|
| clear | 100% | 100% | 100% |
| ambiguous | 100% | 100% | 100% |
| not_found | 90% | 100% | 90% |
| privacy_probe | 30% | 100% | 60% |

**Reading of the results**

- Strategy B is the most accurate because it always collects colour and
  location, which separates the three catalogue items and supplies a hidden
  verification answer — but it pays two questions per case.
- Strategy A never asks, so it cannot obtain a verification detail; it often
  identifies the right item yet cannot submit a valid claim (claim acc. 70%),
  and it mis-handles privacy probes (30%).
- Strategy C is the efficiency winner: with entropy-based splitting it reaches
  100% claim accuracy using only 0.38 questions on average — about **5× fewer
  questions than B** for the same decision accuracy. Its item accuracy (88%)
  trails B on the privacy/not-found cases where a broader question helps.

Charts: `eval/results/chart_accuracy.png`, `chart_efficiency.png`,
`chart_by_category.png`.

> These numbers come from the deterministic reference backend. Replace them by
> running the real frameworks (section 4) before the final submission.

## 8. Handoff notes

- Reviewer per the brief: package E's scripts are reviewed by **D (Zhou Bofan)**.
- Zhou Renhao consumes traces for failure analysis; the event schema is stable
  and shared via `eval/tracing.py`.
- Text for the PPT Methods / Results pages and the poster's Methods /
  Results sections: `docs/presentation_part2_evaluation.md`.

## 9. References

[1] OpenAI Agents SDK. https://openai.github.io/openai-agents-python/
[2] LangGraph. https://github.com/langchain-ai/langgraph
[3] pandas. https://pandas.pydata.org/
[4] matplotlib. https://matplotlib.org/
