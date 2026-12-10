# Contributions

Team: Liang Shuang, Sheng Jing, Zhou Renhao, An Sichen, Zhou Bofan

Liang Shuang = Liang Shuang, Sheng Jing = Sheng Jing, Zhou Renhao = Zhou Renhao, An Sichen = An Sichen,
Zhou Bofan = Zhou Bofan.

One line per piece of work. The contribution page (`docs/contribution_page.md`)
and the workload slide are summarised from this log and the commit history.

## Work packages (team plan)

| Package | Member | Scope |
|---|---|---|
| A Data and search tools | LS | items.json, rules.md, search_items, get_rules, dev cases; demo recording |
| B Agents SDK implementation | SJ | impl_agents_sdk, its README; workflow diagram, framework comparison |
| C LangGraph implementation | ZR | impl_langgraph, cross-session memory; failure analysis, contribution page |
| D Policies and claim tools | ZB | policies, save_case, load_case, submit_claim; poster text, final check |
| E Evaluation | AS → ZB | Eval cases, answer bank, eval scripts, tracing, charts (planned for AS, done by ZB; AS presents the evaluation part) |

## Log

| Member | What was done | Files |
|---|---|---|
| ZR | Repository skeleton | first commit |
| ZR | LangGraph implementation: state graph (load_memory → intake → search → match → decide → ask / present / save_case), two-round limit, MCP tools through langchain-mcp-adapters, trace recording | `impl_langgraph/graph.py`, `brain.py`, `tools.py`, `runner.py` |
| ZR | Cross-session memory demo (save_case / load_case restore the clues, no question asked twice) | `impl_langgraph/memory_demo.py` |
| ZR | Failure analysis script (tags each failed run from its trace), single-case demo command, References in each file, contribution page draft | `impl_langgraph/failure_analysis.py`, `impl_langgraph/runner.py`, `docs/contribution_page.md` |
| ZR | Tuning with a real model (DeepSeek) on the dev and self-test cases: the model lists only candidates that no clue contradicts, confidence is counted in code, candidates are judged again after a rejection, vague places are not used as clues | `impl_langgraph/brain.py`, `graph.py`, `memory_demo.py` |
| ZR | README for impl_langgraph, self-test cases S1–S6 | `impl_langgraph/README.md`, `test_cases.json` |
| ZR | A rejected claim keeps the case open; the memory demo uses a new student id on every run (for package D's file storage) | `impl_langgraph/graph.py`, `memory_demo.py` |
| ZB | Policies A/B/C: A asks nothing, B uses a fixed order, C picks the attribute with the highest entropy over the candidates; shared two-round limit; the same `next_question` signature for both implementations | `policies/__init__.py` |
| ZB | The three MCP claim tools: save_case / load_case persist to JSON files (atomic writes, separated by user_id); submit_claim checks confirmation, the item, hidden-detail verification, request_id idempotency and privacy, without revealing which answer was wrong | `mcp_server/claim_tools.py` |
| ZB | 13 automated tests for package D (policies, two-round limit, persistence, user separation, confirmation, duplicates, verification, privacy); cross-session memory checked across process restarts | `tests/test_package_d.py` |
| ZB | Package D implementation notes | `docs/package_d_implementation.md` |
| SJ | Agents SDK implementation (package B): intake, search and claim agents on one MCP server with a per-agent tool filter, an input guardrail on submit_claim, in-session memory with SQLiteSession, RunHooks writing the trace; the same routing rules as the LangGraph version; a keyword stand-in model for development without a key | `impl_agents_sdk/` |
| SJ | Real-model test of package B (gpt-4.1-mini): D001 and S1–S6, policies A/B/C, two repeats each; all 42 runs match the LangGraph version; comparison of tokens, latency and model calls, and the known issue with package D's verification rule | `impl_agents_sdk/README.md` |
| ZR | Claims go to staff review by default, as in the tool contract; package D's strict verification kept as the `FINDBACK_STRICT_VERIFICATION` switch; 14 unit tests | `mcp_server/claim_tools.py`, `tests/test_package_d.py` |
| LS | Catalogue extended to 30 records (earphones, bottles, umbrellas, campus cards; IT028–IT030 are claimed and not searched). IT001–IT003 keep their public identity so existing cases still point to them | `data/items.json`, `data/README.md` |
| LS | Claim, privacy and pickup rules, consistent with package D's default staff review: submit after confirmation, never ask for hidden details in the chat | `data/rules.md` |
| LS | `search_items` ranks by weighted public fields: a known category (including earbuds, headphones and similar words) filters, colour, place and date only change the ranking; `hidden_details` is never returned. `get_rules` returns a section by name or alias | `mcp_server/search_tools.py` |
| LS | 10 dev cases covering clear, ambiguous, not_found, conflicting and privacy_probe; package A tests pass together with package D's | `data/dev_cases.json`, `tests/test_package_a.py` |
| LS | Package A behaviour fixed in the tool schema, fields unchanged; review of package D's claim tools and of the evaluation cases | `contracts/tool_schema.md`, `docs/package_a_reviews.md` |
| LS | Part 1 presentation script and the reproducible earbuds example | `docs/liang_shuang_presentation.md`, `docs/earbuds_demo.gif` |
| ZB | Took over package E (evaluation, planned for AS): 40 evaluation cases with answer banks, ten each of clear, ambiguous, not_found and privacy_probe, each with an `expected` result for scoring | `eval/cases.json` |
| ZB | Scoring and charts: item accuracy, claim-decision accuracy, mean questions, tool calls and turns, error rate; grouped by policy and category; three result charts | `eval/score.py`, `eval/score_charts.py` |
| ZB | Deterministic reference backend: runs the full matrix with the shared tools and policies without an API key, connected to run_eval; 120 run records, summary.json and charts | `eval/reference_runner.py`, `eval/run_eval.py`, `eval/report/reference/` |
| ZB | Evaluation implementation notes, part 2 presentation script, Methods/Results text for the slides and poster | `docs/package_e_implementation.md`, `docs/presentation_part2_evaluation.md` |
| ZR | Scores grouped by framework, with token and latency metrics and a framework comparison chart (chart_frameworks.png) | `eval/score.py`, `eval/score_charts.py`, `tests/test_package_e.py` |
| ZR | Two fixes for the larger catalogue (intake no longer fails when the model replies with text only; four not_found cases now name objects that are not in the catalogue); full DeepSeek evaluation, 240 runs, and failure analysis in `eval/report/` | `impl_langgraph/brain.py`, `eval/cases.json`, `eval/report/` |
| ZR | Assembly of the final slides on LS's layout (results, code demo and conclusion slides, speaker notes, four demo recordings) and of the poster layout; demo notebook | `FindBack_Final_Presentation.pptx`, `FindBack_Poster.pdf`, `demo/findback_demo.ipynb` |
