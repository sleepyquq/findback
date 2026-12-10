# FindBack
# Team: Liang Shuang, Sheng Jing, Zhou Renhao, An Sichen, Zhou Bofan
# Package C (owner: Zhou Renhao): LangChain / LangGraph implementation (Group 2).

"""Entry point the eval script calls for the LangGraph version.

    python -m eval.run_eval --framework langgraph --cases data/dev_cases.json --repeats 1

Run one case and print the conversation (for the live demo):

    python -m impl_langgraph.runner D001 --policy C

Each call runs one conversation: it starts the MCP server, runs the graph in
graph.py with the simulated user, and returns the run-record fields from
contracts/run_output.md.

Environment switches (development only, never for reported results):
    FINDBACK_BRAIN=rules   keyword stand-in instead of the model (no API key needed)
    FINDBACK_TOOLS=local   call the tool functions in-process instead of over MCP
"""

import argparse
import asyncio
import json
from pathlib import Path

from eval.simulated_user import SimulatedUser
from eval.tracing import Trace
from impl_langgraph.brain import item_categories, make_brain
from impl_langgraph.graph import Deps, graph, initial_state
from impl_langgraph.tools import ToolClient, open_tools


# ---------------------------------------------------------------------------
# Section: Running one case

async def run_conversation(tools: ToolClient, user: SimulatedUser, policy: str,
                           trace: Trace, resume: bool = False) -> dict:
    """Run the graph once over an open tool connection. Returns the final state."""
    # A new model client per conversation: its async HTTP client belongs to
    # the event loop of this run (run_case starts a new loop each time).
    deps = Deps(brain=make_brain(), tools=tools, user=user, trace=trace,
                categories=item_categories())
    state = initial_state(user.case["user_id"], policy, user.opening(), resume=resume)
    return await graph.ainvoke(state, context=deps, config={"recursion_limit": 50})


def to_run_record(final: dict, trace: Trace, tools: ToolClient) -> dict:
    """The fields of a run record that the implementation fills in."""
    return {
        "final_item_id": final.get("final_item_id"),
        "claim_status": final.get("claim_status"),
        "questions_asked": final.get("questions_asked", []),
        # num_turns: messages from the student, including the opening.
        "num_turns": sum(e["type"] == "user" for e in trace.events),
        "num_tool_calls": tools.num_calls,
        "total_tokens": final.get("tokens", 0),
    }


async def _run_case(case: dict, policy: str, trace: Trace) -> dict:
    async with open_tools(trace) as tools:
        final = await run_conversation(tools, SimulatedUser(case), policy, trace)
        return to_run_record(final, trace, tools)


def run_case(case: dict, policy: str, trace: Trace) -> dict:
    """Run one conversation for one case under one policy.

    The user side is played by SimulatedUser(case). Every step is recorded in
    trace. Each case gets a fresh MCP server process, so runs do not share
    memory; the cross-session memory demo is in memory_demo.py.
    """
    return asyncio.run(_run_case(case, policy, trace))


# ---------------------------------------------------------------------------
# Live demo: one case, printed as a conversation.

ROOT = Path(__file__).resolve().parent.parent


def print_conversation(trace: Trace, show_results: tuple[str, ...] = ()) -> None:
    """Print a trace as a readable conversation, tool calls included."""
    for e in trace.events:
        if e["type"] == "user":
            print(f"  student : {e['content']}")
        elif e["type"] == "question":
            print(f"  agent   : {e['content']}   [asks: {e['attribute']}]")
        elif e["type"] == "agent":
            print(f"  agent   : {e['content']}")
        elif e["type"] == "tool_call":
            print(f"  tool    > {e['name']}({json.dumps(e['args'], ensure_ascii=False)})")
        elif e["type"] == "tool_result":
            if e["name"] == "search_items":
                ids = [i["item_id"] for i in e["result"].get("items", [])]
                print(f"  tool    < candidates {ids}")
            elif e["name"] in show_results:
                print(f"  tool    < {e['name']} -> {json.dumps(e['result'], ensure_ascii=False)}")


def find_case(case_id: str) -> dict:
    for path in [ROOT / "eval" / "cases.json", ROOT / "data" / "dev_cases.json",
                 ROOT / "impl_langgraph" / "test_cases.json"]:
        for case in json.loads(path.read_text(encoding="utf-8")):
            if case["case_id"] == case_id:
                return case
    raise SystemExit(f"case {case_id} not found in eval/cases.json, data/dev_cases.json "
                     f"or impl_langgraph/test_cases.json")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Run one FindBack case with the LangGraph version.")
    parser.add_argument("case_id", help="e.g. D001 (dev), E001 (eval) or S5 (package C self-test)")
    parser.add_argument("--policy", default="C", choices=["A", "B", "C"])
    args = parser.parse_args()

    case = find_case(args.case_id)
    trace = Trace()
    record = run_case(case, args.policy, trace)  # the same function the eval script calls
    print(f"\nCase {case['case_id']} ({case.get('category')}), policy {args.policy}\n")
    print_conversation(trace, show_results=("submit_claim", "save_case"))
    print(f"\nExpected : {case.get('expected')}")
    print(f"Run record: {json.dumps(record, ensure_ascii=False)}")
    print(f"latency  : {trace.elapsed()} s (includes starting the MCP server)")


# ---------------------------------------------------------------------------
# References
# Numbers [1]-[4] follow README.md; [5]+ are added by package C.
# [3] LangGraph. https://github.com/langchain-ai/langgraph
