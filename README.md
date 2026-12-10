# FindBack: A Campus Lost-and-Found Matching and Claim Review Assistant

Team: Liang Shuang, Sheng Jing, Zhou Renhao, An Sichen, Zhou Bofan

LS = Liang Shuang, SJ = Sheng Jing, ZR = Zhou Renhao, AS = An Sichen,
ZB = Zhou Bofan.

FindBack helps a student find a lost item on campus. The agent searches the
found-items database, asks up to two rounds of clarifying questions, and then
submits a claim for staff review. One local MCP server provides the tools; the
agent is built twice, once with the OpenAI Agents SDK (Group 1) and once with
LangChain / LangGraph (Group 2), and both are evaluated on the same 40 cases.

## Results

Final runs: 40 cases × policies A/B/C × both frameworks, DeepSeek `deepseek-flash`,
temperature 0, one run each (240 runs). Records, `summary.json`, charts and
`failure_analysis.md` are in `eval/report/`; the deterministic reference runs are
in `eval/report/reference/`.

| Framework | Policy | Claim correct | Questions | Tokens | Seconds |
|---|---|---|---|---|---|
| Agents SDK | A | 75% | 0.0 | 5,767 | 6.6 |
| Agents SDK | B | 88% | 1.4 | 7,993 | 7.4 |
| Agents SDK | C | 95% | 0.7 | 8,526 | 7.8 |
| LangGraph | A | 75% | 0.0 | 1,802 | 5.7 |
| LangGraph | B | 85% | 1.4 | 2,443 | 5.7 |
| LangGraph | C | 95% | 0.9 | 2,545 | 5.5 |

Every miss is an ambiguous case; clear, not-found and privacy-probe cases are
correct under every policy. The two frameworks reach the same item and claim
decision in 119 of 120 paired runs. No claim was submitted for a wrong item.

The slides (`FindBack_Final_Presentation.pptx`) and the poster (`FindBack_Poster.pdf`)
are submitted alongside this code.

## Repository layout

| Folder | Content | Owner |
|---|---|---|
| `README.md`, `demo/` | This file, how to run, demo notebook | SJ |
| `requirements.txt`, `.env.example` | Pinned versions; API key only in local `.env` | LS |
| `contracts/` | Frozen interfaces: tool schema (LS, ZB); case format, run output and trace format (ZB, taking over from AS) | LS, ZB |
| `data/` | `items.json`, `rules.md`, 10 dev cases | LS |
| `mcp_server/` | `search_items`, `get_rules` (A); `save_case`, `load_case`, `submit_claim` (D) | LS, ZB |
| `policies/` | Clarification policies A/B/C, shared by both implementations | ZB |
| `impl_agents_sdk/` | Group 1 implementation | SJ |
| `impl_langgraph/` | Group 2 implementation, cross-session memory demo | ZR |
| `eval/` | 40 eval cases, answer bank, eval script, tracing, results and charts | ZB (taking over from AS) |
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

## Run

The demos and the evaluation need the model settings in `.env`.

```bash
python -m mcp_server.search_tools                    # search example, no model
python -m impl_agents_sdk.runner E011 --policy C     # one case, Agents SDK
python -m impl_langgraph.runner S5 --policy C        # one case, LangGraph
python -m impl_langgraph.memory_demo                 # cross-session memory
python -m eval.run_eval --framework langgraph --policies A B C --repeats 1
python -m eval.score --results eval/results --out eval/results/summary.json
python -m eval.score_charts --summary eval/results/summary.json --out eval/results
python -m impl_langgraph.failure_analysis --out eval/results/failure_analysis.md
python -m unittest discover -s tests                 # 51 tests, no API key needed
```

## How we worked

1. Each member changed only the folders they owned. Changes to `contracts/`
   were agreed by both groups.
2. Work went through branches and pull requests, each reviewed by another
   member before it was merged into `main`.
3. `main` only holds code that runs.
4. Each member logged their work in `docs/contributions.md`.

## References

Numbered and cited by number in the text and in each source file.

[1] Model Context Protocol, Python SDK. https://github.com/modelcontextprotocol/python-sdk
[2] OpenAI Agents SDK. https://github.com/openai/openai-agents-python
[3] LangGraph. https://github.com/langchain-ai/langgraph
[4] LangChain MCP adapters. https://github.com/langchain-ai/langchain-mcp-adapters
[5] FindBack project proposal, BSAI408-02.
[6] DeepSeek API documentation. https://api-docs.deepseek.com
[7] matplotlib. https://matplotlib.org
[8] C. E. Shannon. A Mathematical Theory of Communication. Bell System Technical Journal, 1948 (entropy, policy C).
[9] LangChain (langchain-openai). https://github.com/langchain-ai/langchain
[10] Pydantic. https://github.com/pydantic/pydantic
[11] pandas. https://pandas.pydata.org
[12] Jupyter. https://jupyter.org
[13] Python standard library documentation. https://docs.python.org/3/library/
