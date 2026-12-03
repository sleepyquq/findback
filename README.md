# FindBack: A Campus Lost-and-Found Matching and Claim Review Assistant

Team: LS, SJ, ZR, AS, ZB

FindBack helps a student find a lost item on campus. The agent searches the
found-items database, asks up to two rounds of clarifying questions, and then
submits a claim for staff review. One local MCP server provides the tools; the
agent is built twice, once with the OpenAI Agents SDK (Group 1) and once with
LangChain / LangGraph (Group 2), and both are evaluated on the same 40 cases.

## Schedule

| Date | Done by end of day |
|---|---|
| 12/8 (Tue) | Tool schema and model fixed; policy module and MCP tools usable |
| 12/9 (Wed) | Both implementations pass the dev cases; slides and poster drafted except results |
| 12/10 (Thu) | Morning: eval finished, failure analysis handed over. Afternoon: results added. Evening: rehearsal, final check, submission |
| 12/11 (Fri) | Presentation |

## Repository layout

| Folder | Content | Owner |
|---|---|---|
| `README.md`, `demo/` | This file, how to run, demo notebook | SJ |
| `requirements.txt`, `.env.example` | Pinned versions; API key only in local `.env` | LS |
| `contracts/` | Frozen interfaces: tool schema (LS, ZB); case format, run output and trace format (AS) | LS, ZB, AS |
| `data/` | `items.json`, `rules.md`, 10 dev cases | LS |
| `mcp_server/` | `search_items`, `get_rules` (A); `save_case`, `load_case`, `submit_claim` (D) | LS, ZB |
| `policies/` | Clarification policies A/B/C, shared by both implementations | ZB |
| `impl_agents_sdk/` | Group 1 implementation | SJ |
| `impl_langgraph/` | Group 2 implementation, cross-session memory demo | ZR |
| `eval/` | 40 eval cases, answer bank, eval script, tracing, results and charts | AS |
| `docs/contributions.md` | Contribution log | Everyone |

## Setup

Python 3.11. All versions are pinned in `requirements.txt`.

```bash
python -m venv .venv
.venv\Scripts\activate          # Windows; macOS/Linux: source .venv/bin/activate
pip install -r requirements.txt
copy .env.example .env          # then put your own API key in .env
```

Check that the MCP server starts (it waits silently for a client; Ctrl+C to stop),
and that the eval pipeline runs with a fake implementation:

```bash
python -m mcp_server.server
python -m eval.run_eval --framework fake --repeats 1
```

## How we work

1. Change only the folders you own. Changes to `contracts/` must be posted in
   the group chat first and agreed by both groups.
2. Work on your own branch (`git checkout -b <your-name>/<topic>`), open a pull
   request, and ask your reviewer before merging into `main`:
   A reviews D, B and C review each other, E reviews A, D reviews E.
3. `main` only holds code that runs.
4. Write clear commit messages. Log what you did in `docs/contributions.md`.

## References

Numbered, cited by number in the text, URLs with access date.
Add anything else you use, including code or ideas from the Internet.

[1] Model Context Protocol, Python SDK. https://github.com/modelcontextprotocol/python-sdk (accessed 2026-12-04)
[2] OpenAI Agents SDK. https://github.com/openai/openai-agents-python (accessed 2026-12-04)
[3] LangGraph. https://github.com/langchain-ai/langgraph (accessed 2026-12-04)
[4] LangChain MCP adapters. https://github.com/langchain-ai/langchain-mcp-adapters (accessed 2026-12-04)
