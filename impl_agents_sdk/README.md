# FindBack: OpenAI Agents SDK implementation (Group 1)

Team: LS, SJ, ZR, AS, ZB

Package B. The FindBack workflow built with the OpenAI Agents SDK [2] on the
shared MCP server [1], the shared policy module (`policies/`) and the shared
simulated user (`eval/simulated_user.py`).

## Files

| File | What it does |
|---|---|
| `findback_agents.py` | The three agents, their instructions and report tools, the shared MCP server with a per-agent tool filter, and the `submit_claim` guardrail |
| `runner.py` | The code loop around the agents; `run_case` for the eval script; single-case demo command |
| `rule_model.py` | Keyword stand-in for the model (SDK `Model` interface), development only |

## Agents

| Agent | Tools | Returns |
|---|---|---|
| `intake_agent` | `report_clues` | Clues from the opening message: description, category, colour, brand, location, date |
| `search_agent` | MCP `search_items`, `report_match` | Calls `search_items` itself, then lists the candidates no clue conflicts with. Keeps an in-session memory (`SQLiteSession`): in later rounds it sees its earlier searches, the answers and the rejected items |
| `claim_agent` | MCP `submit_claim`, `save_case` | Submits the confirmed claim or saves an open case, then tells the student what happens next |

The agents hand back structured results by calling a report tool
(`StopAtTools`) that writes into the run context (`Conversation`). This is
plain function calling, so it also works with OpenAI-compatible providers.

## Workflow

```
intake_agent -> search_agent -> decide
decide --one consistent candidate--> show it --confirmed--> claim_agent: submit_claim -> end
                                             --rejected---> search_agent (without that item)
decide --several / none--> ask policies.next_question (at most 2) --answer--> search_agent
                                                                  --"I don't remember"--> next question
decide --no question left--> claim_agent: save_case -> end
```

- **Routing is code, not the model**, with the same rules as the LangGraph
  version, so the two implementations differ in the framework, not in the
  policy. One consistent candidate is *high* confidence and is shown; several
  or none means ask, or save the case when no question is left.
- **One MCP server process** per conversation (`MCPServerStdio`). A dynamic
  tool filter gives each agent only its own tools.
- **Guardrail**: a tool input guardrail rejects any `submit_claim` call whose
  `item_id` is not the item the student confirmed, or whose `request_id`,
  `user_id` or `confirmed` is wrong. The model cannot submit an unconfirmed
  claim, whatever it is told.
- **Trace**: `RunHooks` record every MCP tool call and result in the shared
  `Trace`. The report tools are internal and are not counted in
  `num_tool_calls`. Tokens are the SDK's usage summed over all agent runs.
- The SDK's own tracing is turned off: it uploads to OpenAI, and we report our
  own trace.

## Run

Settings come from `.env` (`OPENAI_API_KEY`, `OPENAI_BASE_URL`, `MODEL_NAME`),
the same model as the LangGraph version. Chat Completions is used, so
DeepSeek or Qwen work through `OPENAI_BASE_URL`.

```bash
python -m impl_agents_sdk.runner D001 --policy C
python -m eval.run_eval --framework agents_sdk --cases data/dev_cases.json --repeats 1
python -m eval.run_eval --framework agents_sdk --policies A B C --repeats 3
```

Without an API key, for development only (never for reported results):

```bash
FINDBACK_BRAIN=rules python -m impl_agents_sdk.runner D001 --policy C
```

With the keyword stand-in, this version and the LangGraph version give the
same final item, claim status, questions and number of turns on D001 and the
self-test cases S1–S6 (`impl_langgraph/test_cases.json`) under all three
policies.

## Self-test with a real model (2026-12-10)

Dev case D001 and the six cases in `impl_langgraph/test_cases.json`, policies
A/B/C, two repeats each, model `gpt-4.1-mini` (OpenAI, temperature 0). The
LangGraph version was run on the same cases with the same model for
comparison. The team model for the evaluation is not fixed yet. GPT-5-family
reasoning models only accept the default temperature, and both versions set
`temperature=0`.

| Policy | Runs | Correct | Failures |
|---|---|---|---|
| A | 14 | 10 | S3, S5: two candidates fit and policy A asks nothing, so the case is saved |
| B | 14 | 12 | S3: the student remembers nothing, so no question can separate the candidates |
| C | 14 | 12 | S3: as above |

- In all 42 runs this version and the LangGraph version gave the same final
  item, claim status, questions and number of turns. Both repeats gave the
  same result for every case, and no run crashed.
- These are the same results the LangGraph version got with DeepSeek
  (`impl_langgraph/README.md`).

Cost per conversation, over the same 42 runs:

| | Agents SDK (this version) | LangGraph |
|---|---|---|
| Tokens, mean (range) | 2,916 (2,361–4,474) | 755 (339–1,334) |
| Latency, mean (range) | 7.4 s (5.7–11.0 s) | 2.7 s (1.4–4.4 s) |
| Model calls, one search, no question | 5 (intake 1, search 2, claim 2) | 2 (clues 1, judgement 1) |

Here the agents call the MCP tools themselves and write the reply to the
student, so the search and claim agents each need one model call to choose
the tool and one more after its result, and every call resends that agent's
instructions and tool schemas. The LangGraph version calls the tools from
graph nodes and writes the replies from templates, so the model only extracts
clues and judges candidates. Part of the cost gap comes from this design
choice, not from the frameworks themselves: say so in the framework
comparison. Latency includes starting the MCP server for each case.

## Known limits

- `verification` in `submit_claim` holds the clues the student gave, as in the
  LangGraph version. The agents never see `hidden_details`, so they cannot ask
  a verification question. With package D's claim tools (branch
  `package-d-zhou-bofan`), a claim needs at least one correct hidden-detail
  answer, so every claim in both versions is rejected. Fixing this needs a way
  for the agent to learn which verification question to ask, which is a
  change to `contracts/tool_schema.md`.

## References

Numbers follow the main README.

[1] Model Context Protocol, Python SDK. https://github.com/modelcontextprotocol/python-sdk (accessed 2026-12-04)
[2] OpenAI Agents SDK. https://github.com/openai/openai-agents-python (accessed 2026-12-04)
