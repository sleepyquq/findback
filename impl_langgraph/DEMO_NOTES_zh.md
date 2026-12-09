# 代码演示第 2 段讲稿（Zhou Renhao，4 分钟）

个人讲稿，不属于提交的代码；最终提交时可以不放进去。

内容：impl_langgraph、跨会话记忆、用评测脚本现场跑一个用例。只讲自己写的代码；问到 MCP 工具、追问策略、评测细节，交给 LS / ZB / AS 回答。

## 开讲前准备

1. 在 `findback` 目录打开终端，激活环境：

   ```powershell
   .venv\Scripts\activate
   ```

2. 编辑器里先打开 `impl_langgraph/graph.py`，停在顶部的 docstring（流程图在那里）。
3. 先把下面两条演示命令各跑一遍，确认能用。还要提前录好一段备用录屏，现场出问题就直接放录屏。
   - 没有 API key 时，命令前先设 `$env:FINDBACK_BRAIN="rules"`（关键词替身）。
   - 正式答辩最好用真模型。
4. 流程图：运行 `python -m impl_langgraph.graph` 会输出 Mermaid 代码，贴到 https://mermaid.live 可以导出图片，放进 PPT 或开着备用。

## 时间分配

| 时间 | 内容 | 屏幕 |
|---|---|---|
| 0:00–0:20 | 开场 | 流程图 |
| 0:20–1:30 | 状态图和路由 | `graph.py`：State、decide |
| 1:30–2:30 | 现场跑一个用例 | 终端：命令 1 |
| 2:30–3:30 | 跨会话记忆 | 终端：命令 2 |
| 3:30–4:00 | 小结 + 向观众提问 | 流程图 |

## 讲稿（英文，约 480 词）

**0:00 开场**

> I built the Group 2 version with LangGraph. It uses the same MCP server, the same policy module and the same simulated user as Sheng Jing's version. The difference is how the workflow is controlled.

**0:20 状态图和路由**（指着流程图和 `State`、`decide`）

> In LangGraph the workflow is an explicit state graph. The shared state holds the clues, the candidate IDs, the questions already asked and the confirmation, exactly the state from our proposal.
>
> The model is only used in two nodes: intake reads the student's message into structured clues, and match lists which candidates are consistent with those clues. The code then counts them: one consistent candidate is high confidence, several is medium, none is low. Everything else is a rule in code.
>
> The decide node is the core. If one candidate matches with high confidence, we show it. Otherwise we ask the policy module for the next attribute, at most two questions. If we cannot ask any more, we save an unresolved case instead of guessing. A claim is only submitted after the student confirms that exact item, and with one request ID per conversation, so a retry cannot create a duplicate claim.

**1:30 现场跑一个用例**（命令 1）

```powershell
python -m impl_langgraph.runner S5 --policy C
```

（S5 在 `impl_langgraph/test_cases.json`：学生只说 "earphones"，库里有两副耳机，问一次颜色就能分开。备用：`D001` 是不用追问直接认领的例子。）

> This calls run_case, the same function the evaluation script calls. The student only says "earphones", and two items fit. So the graph asks the colour, the student says black, the new search leaves only one consistent candidate, and the student confirms it. You can see every tool call to the MCP server, and at the end the run record that goes into our results file.

**2:30 跨会话记忆**（命令 2）

```powershell
python -m impl_langgraph.memory_demo
```

> Now cross-session memory. In session one the student lost earphones, is not sure whether they were the headphones or the earbuds, and does not remember anything else. The graph asks two questions, gets no useful answer, and saves an open case with save_case.
>
> In session two the same student comes back and only says "they were white". load_case restores the description, the clues and the questions already asked. So the graph searches with "earphones" plus "white", does not repeat any question, and the claim goes through.

**3:30 小结和提问**

> To sum up: LangGraph made the routing explicit and easy to test, and every step is in the trace, which we used for the failure analysis.
>
> A question for you: in session two, what should the system do if the student now says a different colour from what they said last time?

（停顿听回答。参考答案：新说法覆盖旧线索，但应该把冲突记下来，必要时转人工审核，不要直接认领。这和代码一致：intake 用新的说法覆盖恢复的线索。）

## 可能被问到的问题

- **为什么不让模型自己决定调哪个工具？**
  答：路由写成规则，结果可复现、好测试；两轮上限和"确认后才提交"这类规则写在代码里，不依赖模型听话。这正好是和 Agents SDK 版本的对比点。
- **"high confidence" 是谁判断的？**
  答：模型只逐个判断哪些候选和线索不冲突（temperature 0，结构化输出），由代码数个数：一个是 high，多个是 medium，没有是 low。一开始让模型直接给把握程度，同样的输入结果会变，改成这样后在 dev 用例上两次重复结果一致。只有 high 才给用户看，其他情况追问或保存 case。
- **跨会话怎么区分用户？**
  答：按 user_id 调 load_case，取该用户最近一个未关闭的 case。认领成功后把 case 标成 claimed。
- **两轮上限怎么保证？**
  答：decide 节点自己检查已问的问题数，追问策略模块里也检查，两层保证；跨会话也算在一起。
- **评测时会不会串数据？**
  答：每个用例启动一个新的 MCP 服务进程，用例之间不共享状态；只有记忆演示有意让两次对话共用一个进程。
- **用户说"不是我的"之后怎么办？**
  答：把这个物品排除，回到 match 节点重新判断剩下的候选；每次排除一个，所以一定会结束。
- **latency 为什么偏高？**
  答：包含每个用例启动 MCP 服务的时间，大约 2–5 秒。
