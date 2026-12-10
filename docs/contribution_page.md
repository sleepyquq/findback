# Workload Distribution and Contribution (draft)

Team: Liang Shuang, Sheng Jing, Zhou Renhao, An Sichen, Zhou Bofan

Draft by ZR for the contribution slide (Presentation part 3, presented by ZB).
Source: the team work plan (FindBack_Final 分工与计划),
`docs/contributions.md` and the commit log. Before submission:

- [x] fill in student IDs (collected by LS)
- [ ] replace initials with full English names (rule: full names in submitted files)
- [ ] check every "Done" line against `docs/contributions.md` and the commits;
      lines marked *planned* are from the work plan and not yet confirmed

## Slide version

| Member | Student ID | Group | Work package | Main contributions |
|---|---|---|---|---|
| Liang Shuang | 1230027767 | Group 1 | A. Data and search tools | 30 item records, rules, ranked `search_items` / `get_rules`, 10 dev cases; slide assembly, earbuds demo |
| Sheng Jing | 1230003777 | Group 1 | B. Agents SDK implementation | Three-agent OpenAI Agents SDK version over MCP; README, demo notebook; architecture diagrams, framework comparison |
| Zhou Renhao | 1230013909 | Group 2 | C. LangGraph implementation | LangGraph state graph over MCP (routing, two-round limit), cross-session memory demo; failure analysis; repository setup, contribution page |
| An Sichen | 1230018091 | Group 2 | E. Evaluation | 40 eval cases and answer bank, eval script, scoring, tracing, charts; results slides |
| Zhou Bofan | 1230003950 | Group 2 | D. Policies and claim tools | Clarification policies A/B/C, `save_case` / `load_case` / `submit_claim`; poster, final check and submission |

Every member presents 4 minutes. Peer review: A reviews D, B and C review each
other, E reviews A, D reviews E.

## Detail (for the speaker notes)

### Liang Shuang (LS), package A
- Done: `data/items.json` (30 records), `data/rules.md`, ranked `search_items`, `get_rules`
- Done: package A section of the tool schema; 10 dev cases; review of ZB's claim tools and of the eval file that is in the repo
- Done: slide deck, earbuds demo (`python -m mcp_server.search_tools` and `docs/earbuds_demo.gif`)
- Student IDs: Liang Shuang 1230027767, Sheng Jing 1230003777, Zhou Renhao 1230013909, An Sichen 1230018091, Zhou Bofan 1230003950
- Presents: Presentation part 1 (title, members, problem, system design, earbuds example)

### Sheng Jing (SJ), package B
- *planned* `impl_agents_sdk/`: three agents, policies A/B/C, in-session memory
- *planned* README, demo notebook; two architecture diagrams; framework comparison
- Presents: code demo part 1

### Zhou Renhao (ZR), package C
- Done: repository skeleton (folders, contract drafts, placeholder tools, eval pipeline)
- Done: `impl_langgraph/` LangGraph version: state graph
  (load_memory, intake, search, match, decide, ask, present, submit_claim,
  save_case), two-round limit, MCP tools through langchain-mcp-adapters, trace recording
- Done: cross-session memory demo (`impl_langgraph/memory_demo.py`)
- Done: failure analysis script (`impl_langgraph/failure_analysis.py`),
  single-case demo command, this contribution page draft
- *planned* failure analysis of the eval runs, handed to AS for the results slide
- Presents: code demo part 2 (LangGraph version, cross-session memory, one live case)

### An Sichen (AS), package E
- *planned* 40 eval cases and answer bank, `eval/run_eval.py`, scoring, charts
- *planned* run output and trace format, `eval/tracing.py`
- *planned* results slides; poster Methods and Results text
- Presents: Presentation part 2 (evaluation design, results, failure analysis)

### Zhou Bofan (ZB), package D
- *planned* `policies/` (A/B/C question choice), `save_case` / `load_case` / `submit_claim`
  (validation, confirmation, duplicates, privacy filter)
- *planned* poster content and layout; final check and submission of all files
- Presents: Presentation part 3 (conclusion, future work, contributions) and the poster
