# FindBack: LangGraph implementation (Group 2)

Team: LS, SJ, ZR, AS, ZB

Package C, owner ZR. The FindBack workflow built with LangGraph [3] on the
shared MCP server [1, 4], the shared policy module (`policies/`) and the
shared simulated user (`eval/simulated_user.py`).

## Files

| File | What it does |
|---|---|
| `graph.py` | State graph: state, nodes and routing rules |
| `brain.py` | The two model calls (intake, match) and a keyword stand-in for development |
| `tools.py` | MCP connection through langchain-mcp-adapters; every call recorded in the trace |
| `runner.py` | `run_case` for the eval script; single-case demo command |
| `memory_demo.py` | Cross-session memory demo (`save_case` / `load_case`) |
| `failure_analysis.py` | Finds failed runs in `eval/results/` and tags the cause from the trace |
| `test_cases.json` | Six self-test cases (S1–S6) used while developing this package |
| `DEMO_NOTES_zh.md` | Speaker notes for code demo part 2 (not part of the submitted code) |

## Workflow

```
START -> load_memory -> intake -> search -> match -> decide
decide --ask------> ask --new clue--> search      (at most 2 questions per case)
                        --no answer--> decide
decide --present--> present --confirmed--> submit_claim -> END
                            --rejected---> match  (judge the remaining candidates)
decide --save-----> save_case -> END              (no supported match: keep the case open)
```

`python -m impl_langgraph.graph` prints the graph as Mermaid.

- **Routing is code, not the model.** The model reads the student's message
  into clues (intake) and lists the candidates that no clue conflicts with
  (match). The code counts them: one consistent candidate is *high*
  confidence, several *medium*, none *low*.
- **decide**: show a candidate only at *high*; otherwise ask the attribute
  chosen by `policies.next_question`; if no question is left, save an
  unresolved case instead of guessing.
- **Two-round limit**: checked in `decide` and in the policy module, counted
  across sessions.
- **Claims**: `submit_claim` only after the student confirms that exact item,
  with one `request_id` per conversation (idempotency key).
- **Memory**: within a conversation the graph state keeps clues, candidates
  and questions asked; across conversations `load_case` restores them.

## Run

From the `findback` folder, with `.env` filled in (see `.env.example`):

```powershell
python -m eval.run_eval --framework langgraph --cases data/dev_cases.json --repeats 1
python -m impl_langgraph.runner S5 --policy C          # one case, printed as a conversation
python -m impl_langgraph.memory_demo                   # cross-session memory
python -m impl_langgraph.failure_analysis --out docs/failure_analysis.md
```

Development switches, never for reported results:
`FINDBACK_BRAIN=rules` (keyword stand-in, no API key) and
`FINDBACK_TOOLS=local` (tool functions in-process instead of MCP).

## Self-test (2026-12-10)

Dev case D001 and the six cases in `test_cases.json`, policies A/B/C, one
run each, model `deepseek-flash` for both implementations, with package D's
policies and claim tools (default verification mode).

| Policy | LangGraph | Agents SDK | Failures |
|---|---|---|---|
| A | 5/7 | 4/7 | S3, S5: two candidates fit and policy A asks nothing, so the case is saved; S6 (SDK only): its search used category `headphones` and found nothing |
| B | 6/7 | 6/7 | S3: the student remembers nothing, so no question can separate the candidates |
| C | 6/7 | 6/7 | S3: as above |

No run crashed. The two versions gave the same result in 20 of 21 runs.
About 1.8k tokens per conversation here, 6.7k in the Agents SDK version.
The memory demo saved the case in session 1 and claimed the item in
session 2 without repeating a question in 4 of 4 runs (earlier tuning runs).

## Known limits

- `verification` in `submit_claim` holds the clues the student gave; the
  agent never sees `hidden_details`, so it cannot ask verification questions.
  The claim is submitted for staff review; with
  `FINDBACK_STRICT_VERIFICATION=1` every claim would be rejected.
- `latency_s` includes starting the MCP server for each case (2–5 s).
- Each case starts a fresh MCP server. Cases and claims are stored in files
  under `mcp_server/state/` (package D), so the memory demo uses a new
  student ID on every run.


## References

Numbers [1]–[4] follow the main README.

[1] Model Context Protocol, Python SDK. https://github.com/modelcontextprotocol/python-sdk (accessed 2026-12-04)
[3] LangGraph. https://github.com/langchain-ai/langgraph (accessed 2026-12-04)
[4] LangChain MCP adapters. https://github.com/langchain-ai/langchain-mcp-adapters (accessed 2026-12-04)
[5] LangChain (langchain-openai). https://github.com/langchain-ai/langchain (accessed 2026-12-08)
