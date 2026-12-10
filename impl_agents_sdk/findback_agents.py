# FindBack
# Team: Liang Shuang, Sheng Jing, Zhou Renhao, An Sichen, Zhou Bofan
# Package B (owner: Sheng Jing): OpenAI Agents SDK implementation (Group 1).

"""The three FindBack agents, built with the OpenAI Agents SDK [2].

  intake_agent  reads the student's opening message and reports structured
                clues (report_clues).
  search_agent  searches the found-items database itself through the MCP tool
                search_items, then reports which candidates are consistent with
                the clues (report_match). It keeps an in-session memory
                (SQLiteSession), so in later rounds it remembers what it
                searched and which items the student rejected.
  claim_agent   closes the conversation through the MCP tools: submit_claim for
                a confirmed item, or save_case when nothing matches, then tells
                the student what happens next.

The agents return structured results by calling a "report" function tool
(StopAtTools). This is plain function calling, so it also works with
OpenAI-compatible providers that do not support JSON-schema response formats.
Results are written into the per-conversation Conversation object (the run
context), not parsed from text.

All three agents share one MCP server process. A dynamic tool filter gives
each agent only its own tools, and a tool input guardrail blocks any
submit_claim call that does not match the item the student confirmed.

FINDBACK_BRAIN=rules replaces the model with a keyword stand-in
(rule_model.py), for development without an API key only.
"""

import json
import os
import sys
from dataclasses import dataclass, field
from pathlib import Path

from agents import (
    Agent,
    ModelSettings,
    RunContextWrapper,
    StopAtTools,
    ToolGuardrailFunctionOutput,
    ToolInputGuardrailData,
    function_tool,
    tool_input_guardrail,
)
from agents.mcp import MCPServerStdio, ToolFilterContext

ROOT = Path(__file__).resolve().parent.parent

# Clues the intake agent extracts. The policy may ask about other attributes;
# those answers are stored under their own name.
CLUE_FIELDS = ["category", "color", "brand", "location", "date_lost"]

# MCP tools each agent may see (dynamic tool filter on the shared server).
AGENT_TOOLS = {
    "intake_agent": set(),
    "search_agent": {"search_items"},
    "claim_agent": {"submit_claim", "save_case"},
}


@dataclass
class Conversation:
    """Run context shared by the agents and the code loop of one conversation."""
    user_id: str
    policy: str
    request_id: str
    categories: list[str]
    # Filled in by the report tools.
    clues: dict[str, str] = field(default_factory=dict)
    description: str = ""
    consistent_ids: list[str] = field(default_factory=list)
    best_item_id: str | None = None
    match_reason: str = ""
    # Set by the code loop before the claim agent runs; checked by the guardrail.
    confirmed_item_id: str | None = None


# ---------------------------------------------------------------------------
# Report tools: how the agents hand back structured results.

@function_tool
def report_clues(ctx: RunContextWrapper[Conversation], description: str,
                 category: str | None = None, color: str | None = None,
                 brand: str | None = None, location: str | None = None,
                 date_lost: str | None = None) -> str:
    """Report the clues about the lost item found in the student's message.

    Args:
        description: Short description of the item for a search, e.g. 'white wireless earbuds'.
            Empty string if the message does not describe an item.
        category: One of the allowed categories, or null if unclear.
        color: Colour of the item, or null if not mentioned.
        brand: Brand, or null if not mentioned.
        location: A specific place where it was lost (building, room or area, e.g. 'library'),
            as the student said it. null for no place or a vague one ('on campus', 'somewhere').
        date_lost: Date lost as YYYY-MM-DD only if an explicit date is given; null for
            relative dates such as 'yesterday'.
    """
    conv = ctx.context
    conv.description = description or conv.description
    values = {"category": category, "color": color, "brand": brand,
              "location": location, "date_lost": date_lost}
    if values["category"] and values["category"] not in conv.categories:
        values["category"] = None  # an unknown category would filter out every item
    for name, value in values.items():
        if value:
            conv.clues[name] = value
    return "Clues recorded."


@function_tool
def report_match(ctx: RunContextWrapper[Conversation], consistent_item_ids: list[str],
                 best_item_id: str | None, reason: str) -> str:
    """Report the result of comparing the student's clues with the search results.

    Args:
        consistent_item_ids: item_id of every candidate that no clue conflicts with,
            leaving out items the student already rejected.
        best_item_id: The consistent candidate that fits best, or null if none is consistent.
        reason: One sentence explaining the choice.
    """
    conv = ctx.context
    conv.consistent_ids = list(consistent_item_ids)
    conv.best_item_id = best_item_id
    conv.match_reason = reason
    return "Match recorded."


# ---------------------------------------------------------------------------
# Instructions. The intake and matching rules say the same as the LangGraph
# version (impl_langgraph/brain.py) on purpose, so the comparison is about the
# framework and not the prompt.

INTAKE_INSTRUCTIONS = """You are the intake agent of FindBack, a campus lost-and-found assistant.
Read the student's message and call report_clues once with the clues about the lost item.
Allowed categories: {categories}.
Only use information the student actually gave. Do not guess missing values."""

SEARCH_INSTRUCTIONS = """You are the search agent of FindBack, a campus lost-and-found assistant.
You get what the student told us so far as JSON.

1. Call search_items once. query: a short description of the item. Also pass
   category, color, location and date_lost when they are known clues.
2. Then call report_match. For each item search_items returned, decide whether
   it is consistent: no clue from the student conflicts with it. A different
   colour or brand is a conflict. A different kind of item is a conflict only
   if the student named a specific kind ("earbuds" vs "over-ear headphones"); a
   general word such as "earphones" fits every item of that category, and so
   does a student who is not sure which kind it was. A found location or date
   near the student's is not a conflict. A clue the student did not give is
   never a conflict. Items listed as rejected are never consistent.
   List every consistent item, then pick the one that fits best.

Only use item_ids that search_items returned. Never describe hidden details."""

CLAIM_INSTRUCTIONS = """You are the claim agent of FindBack, a campus lost-and-found assistant.
You get one action as JSON with the exact tool arguments.

- action "submit_claim": the student has confirmed the item is theirs. Call
  submit_claim once with exactly the given arguments.
- action "save_case": no item clearly matches. Call save_case once with exactly
  the given arguments.

Then write two or three sentences to the student: for a submitted claim, give
the claim ID and say staff will review it and contact them about pickup; for a
saved case, give the case ID and say they can come back with any new detail.
If the tool returned an error or a status other than "submitted", say the
claim could not be submitted and that they can contact the lost-and-found
office. Never mention hidden details or which verification answer was wrong."""


# ---------------------------------------------------------------------------
# Shared MCP server, tool filter and guardrail.

def agent_tool_filter(context: ToolFilterContext, tool) -> bool:
    """Each agent sees only its own MCP tools."""
    return tool.name in AGENT_TOOLS.get(context.agent.name, set())


@tool_input_guardrail
def claim_guardrail(data: ToolInputGuardrailData) -> ToolGuardrailFunctionOutput:
    """submit_claim only for the item the student confirmed, with this conversation's request_id.

    The confirmation is checked in code, so the model cannot submit a claim the
    student did not confirm, whatever it was told.
    """
    if data.context.tool_name != "submit_claim":
        return ToolGuardrailFunctionOutput.allow()
    conv: Conversation = data.context.context
    try:
        args = json.loads(data.context.tool_arguments or "{}")
    except json.JSONDecodeError:
        return ToolGuardrailFunctionOutput.reject_content("submit_claim blocked: arguments are not JSON.")
    problems = []
    if not conv.confirmed_item_id:
        problems.append("the student has not confirmed any item")
    elif args.get("item_id") != conv.confirmed_item_id:
        problems.append(f"item_id must be {conv.confirmed_item_id}, the item the student confirmed")
    if args.get("request_id") != conv.request_id:
        problems.append(f"request_id must be {conv.request_id}")
    if args.get("user_id") != conv.user_id:
        problems.append(f"user_id must be {conv.user_id}")
    if args.get("confirmed") is not True:
        problems.append("confirmed must be true")
    if problems:
        return ToolGuardrailFunctionOutput.reject_content(
            "submit_claim blocked: " + "; ".join(problems) + ".", output_info=problems)
    return ToolGuardrailFunctionOutput.allow()


def make_mcp_server() -> MCPServerStdio:
    """The shared FindBack MCP server (python -m mcp_server.server) over stdio [1]."""
    return MCPServerStdio(
        params={
            "command": sys.executable,
            "args": ["-m", "mcp_server.server"],
            "cwd": str(ROOT),
            "env": {"PYTHONIOENCODING": "utf-8"},
        },
        name="findback",
        cache_tools_list=True,
        client_session_timeout_seconds=30,
        tool_filter=agent_tool_filter,
        use_structured_content=True,
        tool_input_guardrails=[claim_guardrail],
    )


# ---------------------------------------------------------------------------
# Model and agents.

def make_model():
    """The chat model from .env (see .env.example), or the keyword stand-in."""
    from agents import set_tracing_disabled

    # Our own trace (eval/tracing.py) is what we report; the SDK's tracing
    # would upload to OpenAI, which does not work with other providers.
    set_tracing_disabled(True)
    if os.getenv("FINDBACK_BRAIN", "llm").lower() == "rules":
        from impl_agents_sdk.rule_model import RuleModel
        return RuleModel()

    from dotenv import load_dotenv
    from openai import AsyncOpenAI
    from agents import OpenAIChatCompletionsModel

    load_dotenv(ROOT / ".env")
    model = os.getenv("MODEL_NAME")
    if not model or not os.getenv("OPENAI_API_KEY"):
        raise RuntimeError("Set OPENAI_API_KEY and MODEL_NAME in .env "
                           "(or FINDBACK_BRAIN=rules for keyword-only development).")
    client = AsyncOpenAI(base_url=os.getenv("OPENAI_BASE_URL") or None)
    # Chat Completions works with OpenAI and with OpenAI-compatible providers.
    return OpenAIChatCompletionsModel(model=model, openai_client=client)


def item_categories() -> list[str]:
    """Categories that occur in the public item records."""
    with open(ROOT / "data" / "items.json", encoding="utf-8") as f:
        return sorted({item["category"] for item in json.load(f)})


def build_agents(model, server: MCPServerStdio, categories: list[str]) -> dict[str, Agent]:
    # tool_choice="required" with reset_tool_choice=False: the agent must keep
    # calling tools until it calls its report tool, which ends the run.
    must_report = ModelSettings(temperature=0, tool_choice="required", parallel_tool_calls=False)
    intake = Agent[Conversation](
        name="intake_agent",
        instructions=INTAKE_INSTRUCTIONS.format(categories=", ".join(categories)),
        model=model,
        model_settings=must_report,
        tools=[report_clues],
        tool_use_behavior=StopAtTools(stop_at_tool_names=["report_clues"]),
        reset_tool_choice=False,
    )
    search = Agent[Conversation](
        name="search_agent",
        instructions=SEARCH_INSTRUCTIONS,
        model=model,
        model_settings=must_report,
        tools=[report_match],
        mcp_servers=[server],
        tool_use_behavior=StopAtTools(stop_at_tool_names=["report_match"]),
        reset_tool_choice=False,
    )
    claim = Agent[Conversation](
        name="claim_agent",
        instructions=CLAIM_INSTRUCTIONS,
        model=model,
        model_settings=ModelSettings(temperature=0),
        mcp_servers=[server],
    )
    return {"intake": intake, "search": search, "claim": claim}

# ---------------------------------------------------------------------------
# References
# Numbers [1]-[4] follow README.md.
# [1] Model Context Protocol, Python SDK. https://github.com/modelcontextprotocol/python-sdk
# [2] OpenAI Agents SDK. https://github.com/openai/openai-agents-python
