## Contribution entry — Zhou Bofan (Package D)

| 日期 | 成员 | 做了什么 | 文件 / 提交 |
|---|---|---|---|
| 2026-12-10 | ZB | 追问策略 A/B/C 完整实现：A 不追问、B 固定顺序、C 改为基于信息熵的自适应候选拆分；共享两轮追问上限，保持 next_question 签名兼容两套实现 | `policies/__init__.py` |
| 2026-12-10 | ZB | 三个 MCP 工具完整实现：save_case / load_case 改为 JSON 文件持久化（原子写入、按 user_id 隔离）；submit_claim 实现确认、物品状态校验、隐藏特征核验、request_id 幂等去重、隐私字段过滤，且不泄露核验答案 | `mcp_server/claim_tools.py` |
| 2026-12-10 | ZB | 新增 13 项自动化测试（策略、两轮上限、持久化、用户隔离、确认、去重、核验、隐私），在 Python 3.13.5 下全部通过；并做跨进程重启的跨会话记忆验证 | `tests/test_package_d.py` |
| 2026-12-10 | ZB | Package D 实现说明与答辩讲稿（2 分钟结论 + 2 分钟海报） | `docs/package_d_implementation.md`、`docs/zhou_bofan_presentation.md` |

Note: merge these rows into `docs/contributions.md` after reviewing the code
and confirming the implementation on your own checkout.
