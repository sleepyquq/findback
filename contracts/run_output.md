# 运行输出和 trace 格式（草稿）

负责人：AS。两套实现跑完每个用例都按这个格式输出，评测脚本只读这个格式。

## 运行记录

每个对话一行，写进 `eval/results/<run_id>.jsonl`：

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

- `framework`：`agents_sdk` 或 `langgraph`
- `policy`：`A`、`B` 或 `C`
- `repeat`：第几次重复（1–3）
- `claim_status`：`submit_claim` 最后返回的 `status`；没调用则为 `null`

## trace

按时间顺序的事件列表：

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

`type` 取值：`user`、`agent`、`question`、`tool_call`、`tool_result`。
用 `eval/tracing.py` 里的 `Trace` 记录，不要各写各的。
