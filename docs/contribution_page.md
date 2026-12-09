# Workload Distribution and Contribution (draft)

Team: LS, SJ, ZR, AS, ZB

Draft by ZR for the contribution slide (Presentation part 3, presented by ZB).
Source: the team work plan (FindBack_Final 分工与计划, 2026-12-08),
`docs/contributions.md` and the commit log. Before submission:

- [ ] fill in student IDs (collected by LS)
- [ ] replace initials with full English names (rule: full names in submitted files)
- [ ] check every "Done" line against `docs/contributions.md` and the commits;
      lines marked *planned* are from the work plan and not yet confirmed

## Slide version

| Member | Student ID | Group | Work package | Main contributions |
|---|---|---|---|---|
| Liang Shuang | | Group 1 | A. Data and search tools | Item records, rules, `search_items` / `get_rules`, 10 dev cases; slide assembly, demo recording |
| Sheng Jing | | Group 1 | B. Agents SDK implementation | Three-agent OpenAI Agents SDK version over MCP; README, demo notebook; architecture diagrams, framework comparison |
| Zhou Renhao | | Group 2 | C. LangGraph implementation | LangGraph state graph over MCP (routing, two-round limit), cross-session memory demo; failure analysis; repository setup, contribution page |
| An Sichen | | Group 2 | E. Evaluation | 40 eval cases and answer bank, eval script, scoring, tracing, charts; results slides |
| Zhou Bofan | | Group 2 | D. Policies and claim tools | Clarification policies A/B/C, `save_case` / `load_case` / `submit_claim`; poster, final check and submission |

Every member presents 4 minutes. Peer review: A reviews D, B and C review each
other, E reviews A, D reviews E.

## Detail (for the speaker notes)

### Liang Shuang (LS), package A
- *planned* `data/items.json`, `data/rules.md`, `search_items`, `get_rules`
- *planned* tool schema with ZB; 10 dev cases; reviews ZB's claim tools
- *planned* slides: assembly and layout, demo screen recording, student IDs
- Presents: Presentation part 1 (title, members, problem, system design, earbuds example)

### Sheng Jing (SJ), package B
- *planned* `impl_agents_sdk/`: three agents, policies A/B/C, in-session memory
- *planned* README, demo notebook; two architecture diagrams; framework comparison
- Presents: code demo part 1

### Zhou Renhao (ZR), package C
- Done (2026-12-04): repository skeleton (folders, contract drafts, placeholder tools, eval pipeline)
- Done (2026-12-08): `impl_langgraph/` LangGraph version: state graph
  (load_memory, intake, search, match, decide, ask, present, submit_claim,
  save_case), two-round limit, MCP tools through langchain-mcp-adapters, trace recording
- Done (2026-12-08): cross-session memory demo (`impl_langgraph/memory_demo.py`)
- Done (2026-12-10): failure analysis script (`impl_langgraph/failure_analysis.py`),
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
