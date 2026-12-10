# FindBack
# Team: Liang Shuang, Sheng Jing, Zhou Renhao, An Sichen, Zhou Bofan
# Shared: the local MCP server that exposes the five FindBack tools.
# Run: python -m mcp_server.server   (stdio transport)

"""FindBack MCP server.

Both implementations connect to this server over stdio. The tool logic lives
in search_tools.py (package A) and claim_tools.py (package D); this file only
registers the tools, so the two owners rarely touch the same file.
"""

from mcp.server.fastmcp import FastMCP

from mcp_server import claim_tools, search_tools

mcp = FastMCP("findback")


# ---------------------------------------------------------------------------
# Section: MCP tools

@mcp.tool()
def search_items(query: str, category: str | None = None, color: str | None = None,
                 location: str | None = None, date_lost: str | None = None,
                 top_k: int = 5) -> dict:
    """Search unclaimed found items. Returns at most top_k public records, highest score first. Never returns hidden details."""
    return search_tools.search_items(query, category, color, location, date_lost, top_k)


@mcp.tool()
def get_rules(topic: str | None = None) -> dict:
    """Get lost-and-found rules. topic: claim, privacy or pickup; empty for all."""
    return search_tools.get_rules(topic)


@mcp.tool()
def save_case(user_id: str, case: dict, case_id: str | None = None) -> dict:
    """Save the state of a lost-item case so it can be resumed later."""
    return claim_tools.save_case(user_id, case, case_id)


@mcp.tool()
def load_case(user_id: str, case_id: str | None = None) -> dict:
    """Load a saved case, or the user's latest open case if case_id is empty."""
    return claim_tools.load_case(user_id, case_id)


@mcp.tool()
def submit_claim(request_id: str, user_id: str, item_id: str,
                 verification: dict, confirmed: bool) -> dict:
    """Submit a claim for staff review. Only call after the user confirms."""
    return claim_tools.submit_claim(request_id, user_id, item_id, verification, confirmed)


# ---------------------------------------------------------------------------
# Section: Entry point

if __name__ == "__main__":
    mcp.run()

# ---------------------------------------------------------------------------
# References
# Numbers follow README.md.
# [1] Model Context Protocol, Python SDK. https://github.com/modelcontextprotocol/python-sdk
