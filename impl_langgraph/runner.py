# FindBack
# Team: LS, SJ, ZR, AS, ZB
# Package C (owner: ZR): LangChain / LangGraph implementation (Group 2).

"""Entry point the eval script calls for the LangGraph version.

TODO(ZR): graph state, routing, two-round limit, connect to the MCP
server with langchain-mcp-adapters, ask questions through
policies.next_question, cross-session memory via save_case / load_case.
Until the MCP server is ready, develop against mcp_server.search_tools /
claim_tools directly.
"""

from eval.simulated_user import SimulatedUser
from eval.tracing import Trace


def run_case(case: dict, policy: str, trace: Trace) -> dict:
    """Run one conversation for one case under one policy.

    The user side is played by SimulatedUser(case). Record every step in trace.
    Return the fields of a run record listed in contracts/run_output.md:
    final_item_id, claim_status, questions_asked, num_turns, num_tool_calls,
    total_tokens.
    """
    user = SimulatedUser(case)
    raise NotImplementedError("LangGraph implementation not written yet")
