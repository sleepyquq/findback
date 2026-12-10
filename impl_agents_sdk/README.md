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

## References

Numbers follow the main README.

[1] Model Context Protocol, Python SDK. https://github.com/modelcontextprotocol/python-sdk (accessed 2026-12-04)
[2] OpenAI Agents SDK. https://github.com/openai/openai-agents-python (accessed 2026-12-04)
