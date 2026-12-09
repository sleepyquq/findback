# Zhou Bofan — Presentation & Poster Scripts

Speaker: Zhou Bofan (Group 2, Package D)
Both segments end with a short question to the audience (~20 s), as required.

---

## Part 3 — Conclusion, future work and contributions (~2 min)

**[Conclusion — ~50 s]**
Thank you. To conclude the FindBack project: we built a campus lost-and-found
assistant that searches the found-items database, asks up to two clarifying
questions, and submits a claim for staff review. We implemented the same system
twice over one shared MCP server — once with the OpenAI Agents SDK (Group 1)
and once with LangChain / LangGraph (Group 2) — and evaluated both on the same
40 cases with three clarification strategies, A, B and C.

The key architectural result is that the two frameworks offer a real trade-off:
the Agents SDK version is concise and fast to build, while LangGraph gives us
explicit state, routing and cross-session memory. Our evaluation compares them
side by side, so the choice is driven by evidence rather than preference.

**[Future work — ~30 s]**
There are three clear next steps. First, connect the tools to a real campus
lost-and-found database and an authentication service. Second, improve the
adaptive strategy C with learned relevance scoring instead of label entropy.
Third, add a staff review dashboard so submitted claims can actually be
processed end to end.

**[Contributions — ~30 s]**
This was a five-person effort. Liang Shuang built the data and search tools and
co-authored the tool schema. Sheng Jing built the Agents SDK version and the
demo. Zhou Renhao built the LangGraph version and the cross-session memory
demo, and compiled the contribution page. An Sichen built the evaluation set,
scripts, tracing and result charts. I, Zhou Bofan, owned the shared A/B/C
clarification policies and the three claim tools — `save_case`, `load_case`
and `submit_claim` — including persistence, validation, de-duplication and
privacy filtering, and I prepared the poster and this final review.

**[Audience question — ~20 s]**
Before we finish: given our results, which would you deploy first — the simpler
Agents SDK version, or the LangGraph version with explicit state and memory?
Show of hands — and what matters most to you in that choice: speed of
development, or control and recoverability?

---

## Poster — Project overview (~2 min)

**[Problem & idea — ~25 s]**
Our poster starts with the problem: students lose things on campus, and found
items sit in a database that is hard to search. FindBack is a conversational
assistant that finds the item for you and handles the claim.

**[System design — ~35 s]**
The figure in the middle shows the design. A student talks to an agent; the
agent calls a shared local MCP server with five tools — search, rules, save,
load and claim. The same server feeds both implementations, which is what makes
the comparison fair. The policy module decides whether to ask a clarifying
question, with a hard limit of two rounds.

**[Key contribution — ~35 s]**
The part I contributed is the bottom band: the shared policies and the claim
pipeline. Strategy B asks in a fixed order; strategy C picks the question that
best separates the remaining candidates. The claim tool will not submit
without confirmation, checks a hidden detail, blocks duplicate request IDs, and
never writes private data or reveals which answer was wrong. Case state is
stored on disk, so a conversation can resume in a new session.

**[Results & conclusion — ~25 s]**
The results panel compares both frameworks across strategies A, B and C. The
takeaway: both frameworks solve the task; LangGraph costs more structure but
buys explicit state and memory, while the Agents SDK is faster to assemble.

**[Audience question — ~20 s]**
One question from the poster: if you were running a real lost-and-found desk,
would the two clarifying questions save more time than they cost? Where would
you draw the line on asking versus just showing all candidates?
