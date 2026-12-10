# Demo

Team: Liang Shuang, Sheng Jing, Zhou Renhao, An Sichen, Zhou Bofan

`findback_demo.ipynb` walks through the project in order: the shared MCP tools,
the questioning policies, one ambiguous case (E011) in both frameworks, the
cross-session memory demo, and the evaluation results. Run it from this folder
with the repository's Python; the model settings come from `.env`.

Live demo commands, from the repository root:

```powershell
python -m mcp_server.search_tools                   # search example, no model
python -m impl_agents_sdk.runner E011 --policy C    # Group 1, Agents SDK
python -m impl_langgraph.runner S5 --policy C       # Group 2, LangGraph
python -m impl_langgraph.memory_demo                # cross-session memory
```

Each run takes about 10 to 20 seconds. Recordings of the same four runs are on
slides 6, 9, 11 and 12 of `FindBack_Final_Presentation.pptx`, as a backup
if the network or the API fails during the talk.
