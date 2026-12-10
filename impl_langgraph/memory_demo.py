# FindBack
# Team: Liang Shuang, Sheng Jing, Zhou Renhao, An Sichen, Zhou Bofan
# Package C (owner: Zhou Renhao): cross-session memory demo for the LangGraph version.

"""Cross-session memory: a student leaves without a match and comes back later.

    python -m impl_langgraph.memory_demo            # with the model from .env
    python -m impl_langgraph.memory_demo --rules    # keyword stand-in, no API key

Session 1: the student lost "earphones" but is not sure whether they were
headphones or earbuds, and remembers nothing else. Both found earphones fit,
so the graph asks its two questions, gets no answer, and saves an open case
with save_case.

Session 2: the same student returns and only says the colour. load_case
restores the description, the known clues and the questions already asked,
so the graph searches with "earphones" + "white", does not ask again, and the
claim goes through.

Both sessions use one MCP server process, so the demo works whether
save_case / load_case keep cases in memory or in files. Each run uses a new
student ID: with cases stored in files, a fixed ID would let the next run
load the case this run left behind.
"""

import argparse
import asyncio
import os
import uuid

from eval.simulated_user import SimulatedUser
from eval.tracing import Trace

# ---------------------------------------------------------------------------
# Section: Demo settings

USER_ID = f"U_DEMO_{uuid.uuid4().hex[:6]}"  # new student per run
TARGET = "IT001"

SESSION_1 = {
    "case_id": "MEM-1", "user_id": USER_ID, "target_item_id": TARGET,
    "opening": "Hi, I lost my earphones somewhere on campus. I'm not sure if it was "
               "my headphones or my earbuds that I had with me.",
    "answer_bank": {},  # remembers nothing yet
}
SESSION_2 = {
    "case_id": "MEM-2", "user_id": USER_ID, "target_item_id": TARGET,
    "opening": "Hi, I'm back. I remember now: they were white Apple earbuds.",
    "answer_bank": {"color": "white"},
}


# ---------------------------------------------------------------------------
# Section: Two sessions

def show(title: str, trace: Trace, final: dict) -> None:
    from impl_langgraph.runner import print_conversation

    print(f"\n=== {title} ===")
    print_conversation(trace, show_results=("load_case", "save_case"))
    print(f"  state   : clues={final.get('clues')} questions_asked={final.get('questions_asked')} "
          f"case_id={final.get('case_id')} claim_status={final.get('claim_status')}")


async def main(policy: str) -> None:
    # Imported here so that --rules takes effect before the brain is created.
    from impl_langgraph.runner import run_conversation
    from impl_langgraph.tools import mcp_tools

    async with mcp_tools(Trace()) as tools:
        trace1 = Trace()
        tools.trace = trace1
        final1 = await run_conversation(tools, SimulatedUser(SESSION_1), policy, trace1, resume=True)
        show("Session 1: not enough detail", trace1, final1)

        trace2 = Trace()
        tools.trace = trace2
        final2 = await run_conversation(tools, SimulatedUser(SESSION_2), policy, trace2, resume=True)
        show("Session 2: the student returns", trace2, final2)

    repeated = set(final1["questions_asked"]) & set(
        e["attribute"] for e in trace2.events if e["type"] == "question")
    print(f"\nQuestions repeated in session 2: {sorted(repeated) or 'none'}")
    print(f"Item claimed in session 2: {final2.get('final_item_id')} ({final2.get('claim_status')})")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--policy", default="C", choices=["A", "B", "C"])
    parser.add_argument("--rules", action="store_true", help="keyword stand-in instead of the model")
    args = parser.parse_args()
    if args.rules:
        os.environ["FINDBACK_BRAIN"] = "rules"
    asyncio.run(main(args.policy))

# ---------------------------------------------------------------------------
# References
# Numbers [1]-[4] follow README.md; [5]+ are added by package C.
# [1] Model Context Protocol, Python SDK. https://github.com/modelcontextprotocol/python-sdk
# [3] LangGraph. https://github.com/langchain-ai/langgraph
