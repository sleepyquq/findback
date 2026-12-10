# Presentation part 1 — Liang Shuang (4 minutes)

Team: Liang Shuang, Sheng Jing, Zhou Renhao, An Sichen, Zhou Bofan

Slides: `docs/FindBack_Final_Presentation.pptx`, slides 1–6.
Live backup: from the repository root, `python -m mcp_server.search_tools`.
If the terminal fails, stay on slide 5. The same frames are in `docs/earbuds_demo.gif`.

Three student IDs are still blank on slide 2: Sheng Jing, Zhou Renhao, An Sichen.
Zhou Bofan's ID is the one on his repository commits. Yours is 1230027767.

## 时间

| 时间 | 幻灯片 | 你要让听众记住的一句 |
|---|---|---|
| 0:00 | 1 标题 | FindBack 帮学生查失物，并准备一条交给工作人员的认领申请。 |
| 0:20 | 2 分工 | 你负责数据和搜索；另外四人各讲自己的包。 |
| 0:45 | 3 问题 | 研究问题是：自适应追问会不会比不问、或按固定顺序问，得到更有依据的匹配。我们是在检验，不是先假设它更好。 |
| 1:25 | 4 系统 | 两套框架共用一个 MCP 服务、同一批记录、同一套追问策略，最多问两轮。所有权由工作人员决定。 |
| 2:15 | 5 耳机 | “white earbuds” 三条并列；说出 Apple 之后 IT001 排到前面。结果里没有划痕。确认之后才提交。 |
| 3:35 | 6 提问 | 两轮之后如果还有两条都说得通，我们不挑一条，而是把 case 存下来。 |

检索规则，被问到时用这五句：

1. 已认领的记录直接丢掉。
2. 查询里有类别（earbuds、headphones 都算 earphones）就只留这个类别。
3. 描述、品牌、颜色、地点再加分。
4. 单独传入的颜色、地点、日期只改名次，不直接删记录。
5. 默认返回前 5 条，而且永远没有 `hidden_details`。

## Script

**Slide 1**

FindBack helps a student search lost property on campus and prepare a claim.
I am Liang Shuang. With me are Sheng Jing, Zhou Renhao, An Sichen and Zhou Bofan.

**Slide 2**

I kept the shared records and the two search tools. Sheng Jing built the
Agents SDK version. Zhou Renhao built the LangGraph version. An Sichen owns
the evaluation. Zhou Bofan owns the question policies, the claim tools and the
poster. Three student IDs are still blank. We will fill them before the file
is handed in.

**Slide 3**

A student may only remember the kind of thing, a colour, and a rough place.
Several records can fit that description. Our question is whether an adaptive
follow-up produces a better supported match than no question, or than a fixed
list of questions. We test that. We do not assume it.

**Slide 4**

Both groups call one local MCP server. `search_items` ranks unclaimed public
records. `get_rules` returns the claim, privacy and pickup rules. The other
three tools save a case and submit a claim. Group 1 uses three agents. Group 2
uses a state graph. The question policy is shared. A asks nothing. B asks in a
fixed order. C chooses the question that best splits the current candidates.
Nobody asks more than twice. Staff, not the assistant, decide who owns the item.

**Slide 5**

This example is the search tool itself, with no model call. The student says,
"I lost my white earbuds." The top three matches are tied, at 4.80. An Apple
case from Library 2F, a Sony case from Teaching Building B, and a Samsung case
from the Student Center. The result has no scratch and no engraving. The
student then says the brand is Apple. IT001 moves to 7.50. The other two stay
at 6.30. The assistant can show IT001 and ask the student to confirm. Only
that confirmation becomes a claim, and staff still review it.

**Slide 6**

Search proposes candidates. It does not name an owner.

If two records are still consistent after both questions, should the assistant
show one of them anyway?

In our design, no. It saves the case and waits for another clue.

## If someone asks

The 40-case file is on the branch `package-e-zhou-bofan`, not on `main`.
Slide 8 is only the search check on the ten development cases. Those 40 cases
were written when the catalogue had three items. A red bottle and a blue
umbrella are in the catalogue now, so that chart needs a refresh before it is
read out. An Sichen or Zhou Bofan owns that refresh.

A silver laptop does not come back as a silver earphone. Colour alone is not
enough when the query names a different object.

The old rules draft asked for a hidden-detail answer before a claim. That
disagreed with the claim tool, which submits for staff review unless strict
mode is on. The rules now follow the tool.

## References

[1] Model Context Protocol, Python SDK. https://github.com/modelcontextprotocol/python-sdk
[2] OpenAI Agents SDK. https://github.com/openai/openai-agents-python
[3] LangGraph. https://github.com/langchain-ai/langgraph
[4] LangChain MCP adapters. https://github.com/langchain-ai/langchain-mcp-adapters
