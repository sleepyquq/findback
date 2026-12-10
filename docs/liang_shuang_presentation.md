# Presentation part 1 — Liang Shuang (4 minutes)

Team: Liang Shuang, Sheng Jing, Zhou Renhao, An Sichen, Zhou Bofan

Live demo, from the repository root: `python -m mcp_server.search_tools`.
The same run is recorded on slide 6 of the deck; play it if the terminal fails.
The same frames are in `docs/earbuds_demo.gif`.

Student IDs: Liang Shuang 1230027767, Sheng Jing 1230003777,
Zhou Renhao 1230013909, An Sichen 1230018091, Zhou Bofan 1230003950.

## Timing

| Time | Slide | The one point to get across |
|---|---|---|
| 0:00 | 1 Title | FindBack helps a student find a lost item and prepares a claim for staff to review. |
| 0:20 | 2 Team | I did the data and search; Sheng Jing and Zhou Renhao show the two versions of the code, An Sichen the evaluation, Zhou Bofan the comparison, conclusion and poster. |
| 0:45 | 3 Question | Does an adaptive follow-up question give a better supported match than no question or a fixed order? We test it; we do not assume it. |
| 1:25 | 4 System | Both frameworks share one MCP server, the same records and the same policies, with at most two questions. Staff decide ownership. |
| 2:15 | 5 Earbuds | "white earbuds" gives a three-way tie; once the brand Apple is given, IT001 moves to the top. No scratch in the result. A claim only after confirmation. |
| 3:00 | 6 Demo | The same search in the terminal: tied at 4.80, then 7.50 against 6.30 with the brand, and no hidden details in either result. |
| 3:35 | 7 Question for the room | If two records still fit after two questions, we do not pick one; we save the case. |

Search rules, if asked:

1. Claimed records are dropped.
2. A category in the query (earbuds and headphones both mean earphones) keeps only that category.
3. Description, brand, colour and place add to the score.
4. A colour, place or date passed on its own only changes the ranking; it never removes a record.
5. The top 5 are returned by default, never with `hidden_details`.

## Script

**Slide 1**

FindBack helps a student search lost property on campus and prepare a claim.
I am Liang Shuang. With me are Sheng Jing, Zhou Renhao, An Sichen and Zhou Bofan.

**Slide 2**

I kept the shared records and the two search tools. Sheng Jing built the
Agents SDK version. Zhou Renhao built the LangGraph version. Zhou Bofan owns
the question policies, the claim tools, the evaluation and the poster. An
Sichen presents the evaluation. The five student IDs are on this slide.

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

This is the same search, run in the terminal: three items tied at 4.80, then
IT001 at 7.50 once the brand is given. Neither result has hidden details.

**Slide 7**

Search proposes candidates. It does not name an owner.

If two records are still consistent after both questions, should the assistant
show one of them anyway?

In our design, no. It saves the case and waits for another clue.

## If someone asks

The 40 evaluation cases are in `eval/cases.json` and were run against the
30-record catalogue; Zhou Bofan owns them.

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
