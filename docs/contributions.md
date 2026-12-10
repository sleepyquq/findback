# Contributions

Team: LS, SJ, ZR, AS, ZB

每人随手记，一行一件事。最后贡献页从这里和提交记录汇总（ZR 汇总，ZB 讲）。

| 包 | 成员 | 负责内容 |
|---|---|---|
| A 数据与搜索工具 | LS | items.json、rules.md、search_items、get_rules、dev 用例；PPT 汇总、demo 录屏 |
| B Agents SDK 实现 | SJ | impl_agents_sdk、README、demo notebook；架构图、框架对比 |
| C LangGraph 实现 | ZR | impl_langgraph、跨会话记忆；失败分析、贡献页汇总 |
| D 追问策略与认领工具 | ZB | policies、save_case、load_case、submit_claim；海报、终审、提交 |
| E 评测 | AS | 评测用例、answer bank、评测脚本、tracing、图表；结果页 |

## 记录

| 日期 | 成员 | 做了什么 | 文件 / 提交 |
|---|---|---|---|
| 2026-12-04 | ZR | 建仓库骨架 | 首次提交 |
| 2026-12-08 | ZR | LangGraph 实现：状态图（load_memory → intake → search → match → decide → ask / present / save_case）、两轮上限、通过 langchain-mcp-adapters 接 MCP 服务、trace 记录 | `impl_langgraph/graph.py`、`brain.py`、`tools.py`、`runner.py` |
| 2026-12-08 | ZR | 跨会话记忆演示（save_case / load_case 恢复线索、不重复提问） | `impl_langgraph/memory_demo.py` |
| 2026-12-10 | ZR | 失败分析脚本（按 trace 自动归类失败原因）、单用例演示命令、各文件 References、贡献页草稿 | `impl_langgraph/failure_analysis.py`、`impl_langgraph/runner.py`、`docs/contribution_page.md` |
| 2026-12-10 | ZR | 用真模型（DeepSeek）在 dev 和自测用例上调试：模型只列出与线索不冲突的候选，把握程度由代码计数；用户拒绝后重新判断剩余候选；笼统地点不当线索 | `impl_langgraph/brain.py`、`graph.py`、`memory_demo.py` |
| 2026-12-10 | ZR | impl_langgraph 的 README、自测用例（S1–S6）、代码演示讲稿 | `impl_langgraph/README.md`、`test_cases.json`、`DEMO_NOTES_zh.md` |
| 2026-12-10 | SJ | Agents SDK 实现（包 B）：intake / search / claim 三个 agent，共用一个 MCP 服务（按 agent 过滤工具），submit_claim 输入护栏，SQLiteSession 会话内记忆，RunHooks 写 trace；路由规则与 LangGraph 版一致；关键词替身模型用于无 key 开发 | `impl_agents_sdk/` |
| 2026-12-10 | SJ | 用真模型（gpt-4.1-mini）测包 B：D001 和 S1–S6、策略 A/B/C、各两遍，42 次与 LangGraph 版结果全部一致；记录 token、时延和模型调用次数的对比，以及包 D 核验规则带来的已知问题 | `impl_agents_sdk/README.md` |
