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

| 成员 | 做了什么 | 文件 / 提交 |
|---|---|---|
| ZR | 建仓库骨架 | 首次提交 |
| ZR | LangGraph 实现：状态图（load_memory → intake → search → match → decide → ask / present / save_case）、两轮上限、通过 langchain-mcp-adapters 接 MCP 服务、trace 记录 | `impl_langgraph/graph.py`、`brain.py`、`tools.py`、`runner.py` |
| ZR | 跨会话记忆演示（save_case / load_case 恢复线索、不重复提问） | `impl_langgraph/memory_demo.py` |
| ZR | 失败分析脚本（按 trace 自动归类失败原因）、单用例演示命令、各文件 References、贡献页草稿 | `impl_langgraph/failure_analysis.py`、`impl_langgraph/runner.py`、`docs/contribution_page.md` |
| ZR | 用真模型（DeepSeek）在 dev 和自测用例上调试：模型只列出与线索不冲突的候选，把握程度由代码计数；用户拒绝后重新判断剩余候选；笼统地点不当线索 | `impl_langgraph/brain.py`、`graph.py`、`memory_demo.py` |
| ZR | impl_langgraph 的 README、自测用例（S1–S6）、代码演示讲稿 | `impl_langgraph/README.md`、`test_cases.json`、`DEMO_NOTES_zh.md` |
| ZR | 认领被拒时 case 保持未完成；记忆演示每次用新的学生编号（配合包 D 的文件存储） | `impl_langgraph/graph.py`、`memory_demo.py` |
| ZB | 追问策略 A/B/C 完整实现：A 不追问、B 固定顺序、C 改为基于信息熵的自适应候选拆分；共享两轮上限，保持 next_question 签名兼容两套实现 | `policies/__init__.py` |
| ZB | 三个 MCP 工具完整实现：save_case / load_case 改为 JSON 文件持久化（原子写入、按 user_id 隔离）；submit_claim 实现确认、物品校验、隐藏特征核验、request_id 幂等去重、隐私过滤，不泄露核验答案 | `mcp_server/claim_tools.py` |
| ZB | 新增 13 项 Package D 自动化测试（策略/两轮上限/持久化/用户隔离/确认/去重/核验/隐私），全部通过；完成跨进程重启的跨会话记忆验证 | `tests/test_package_d.py` |
| ZB | Package D 实现说明与答辩讲稿（2 分钟结论 + 2 分钟海报） | `docs/package_d_implementation.md`、`docs/zhou_bofan_presentation.md` |
| SJ | Agents SDK 实现（包 B）：intake / search / claim 三个 agent，共用一个 MCP 服务（按 agent 过滤工具），submit_claim 输入护栏，SQLiteSession 会话内记忆，RunHooks 写 trace；路由规则与 LangGraph 版一致；关键词替身模型用于无 key 开发 | `impl_agents_sdk/` |
| SJ | 用真模型（gpt-4.1-mini）测包 B：D001 和 S1–S6、策略 A/B/C、各两遍，42 次与 LangGraph 版结果全部一致；记录 token、时延和模型调用次数的对比，以及包 D 核验规则带来的已知问题 | `impl_agents_sdk/README.md` |
| ZR | 认领核验改为默认交工作人员审核（与接口约定一致），包 D 的严格核验保留为开关 `FINDBACK_STRICT_VERIFICATION`；单元测试 14 个 | `mcp_server/claim_tools.py`、`tests/test_package_d.py` |
| LS | 物品目录扩到 30 条（耳机、水瓶、雨伞、校园卡；IT028–IT030 已认领，不参与检索）。IT001–IT003 的公开身份保持不变，方便已有用例继续指向它们 | `data/items.json`、`data/README.md` |
| LS | 补全 claim / privacy / pickup 规则，和包 D 的默认人工审核一致：确认后提交，不在对话里索要隐藏特征 | `data/rules.md` |
| LS | `search_items` 按公开字段加权排序：已知类别（含 earbuds/headphones 等说法）硬过滤，颜色、地点、日期只改排序；不返回 `hidden_details`。`get_rules` 可按章节和别名取规则 | `mcp_server/search_tools.py` |
| LS | 10 个 dev 用例，覆盖 clear、ambiguous、not_found、conflicting、privacy_probe；包 A 测试与包 D 测试一起通过 | `data/dev_cases.json`、`tests/test_package_a.py` |
| LS | 工具 schema 里包 A 的行为定稿，输入输出字段未改；审阅包 D 认领工具和包 E 现有评测用例 | `contracts/tool_schema.md`、`docs/package_a_reviews.md` |
| LS | 终期 PPT 汇总排版，第 1 段讲稿，耳机例子可复现演示 | `docs/FindBack_Final_Presentation.pptx`、`docs/liang_shuang_presentation.md`、`docs/earbuds_demo.gif` |
| ZB | 接手包 E（评测，原由 AS 负责）：40 个评测用例与 answer bank：clear/ambiguous/not_found/privacy_probe 四类各 10 个，每个含 expected 作为评分基准 | `eval/cases.json` |
| ZB | 评分脚本与图表：物品识别准确率、认领决策准确率、平均追问/工具调用/轮次、错误率；按策略和类别分组，输出三张结果图 | `eval/score.py`、`eval/score_charts.py` |
| ZB | 确定性参考后端：无需 API key 复用共享工具与策略跑通全矩阵，接入 run_eval；产出 120 条运行记录、summary.json 与结果图 | `eval/reference_runner.py`、`eval/run_eval.py`、`eval/report/` |
| ZB | 评测实现说明、4 分钟答辩讲稿（含观众提问）、PPT 与海报的 Methods/Results 文本 | `docs/package_e_implementation.md`、`docs/presentation_part2_evaluation.md`、`docs/contribution_entry_zhou_bofan_package_e.md` |
| ZR | 评分按框架分组，加 token 和时延两项指标、框架对比图（chart_frameworks.png）；PR #8 的贡献记录改记到 ZB 名下 | `eval/score.py`、`eval/score_charts.py`、`tests/test_package_e.py` |
