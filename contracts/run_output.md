# Run output and trace format

Team: Liang Shuang, Sheng Jing, Zhou Renhao, An Sichen, Zhou Bofan

Owner: Zhou Bofan (taking over from An Sichen). Both implementations write one record per
case in this format, and the evaluation scripts read only this format.

## Run record

One line per conversation in `eval/results/<run_id>.jsonl`:

```json
{
  "run_id": "2026-12-06_agents_sdk_B",
  "framework": "agents_sdk",
  "policy": "B",
  "case_id": "E001",
  "repeat": 1,
  "final_item_id": "IT001",
  "claim_status": "submitted",
  "questions_asked": ["color", "location"],
  "num_turns": 5,
  "num_tool_calls": 4,
  "latency_s": 12.3,
  "total_tokens": 3456,
  "error": null,
  "trace": [ ... ]
}
```

- `framework`: `agents_sdk` or `langgraph`
- `policy`: `A`, `B` or `C`
- `repeat`: the repeat number (1-3)
- `claim_status`: the last `status` returned by `submit_claim`; `null` if it
  was not called

## Trace

A list of events in time order:

```json
[
  {"t": 0.0, "type": "user", "content": "I lost my earbuds..."},
  {"t": 1.2, "type": "tool_call", "name": "search_items", "args": {"query": "earbuds"}},
  {"t": 1.5, "type": "tool_result", "name": "search_items", "result": {"items": []}},
  {"t": 2.8, "type": "question", "attribute": "color", "content": "What color are they?"},
  {"t": 2.8, "type": "user", "content": "white"},
  {"t": 6.0, "type": "agent", "content": "I found a match..."}
]
```

`type` is one of `user`, `agent`, `question`, `tool_call`, `tool_result`.
Both implementations record events with `Trace` in `eval/tracing.py`.
