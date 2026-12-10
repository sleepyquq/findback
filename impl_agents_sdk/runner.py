# FindBack
# Team: Liang Shuang, Sheng Jing, Zhou Renhao, An Sichen, Zhou Bofan
# Package B (owner: Sheng Jing): OpenAI Agents SDK implementation (Group 1).

"""Entry point the eval script calls for the Agents SDK version.

    python -m eval.run_eval --framework agents_sdk --cases data/dev_cases.json --repeats 1

Run one case and print the conversation (for the live demo):

    python -m impl_agents_sdk.runner D001 --policy C

One conversation, orchestrated in code around the three agents of
findback_agents.py:

    intake_agent (opening message -> clues)
    loop:
        search_agent (search_items over MCP -> consistent candidates)
        one consistent candidate  -> show it to the student
            confirmed -> claim_agent: submit_claim -> end
            rejected  -> search_agent again, without that item
        otherwise -> ask the attribute from policies.next_question
            (at most MAX_ROUNDS questions) and search again
        no question left -> claim_agent: save_case -> end

The code decides what happens next, the agents do the language work and the
tool calls. Rules are the same as in the LangGraph version, so the two
implementations differ in the framework, not in the policy:
  - at most MAX_ROUNDS clarifying questions, chosen by the shared policy module
  - a candidate is only shown when exactly one candidate is consistent
  - submit_claim only after the student confirmed this exact item
    (enforced by a tool input guardrail), one request_id per conversation

Environment switch (development only, never for reported results):
    FINDBACK_BRAIN=rules   keyword stand-in instead of the model (no API key needed)
"""

import argparse
import asyncio
import json
import uuid
from pathlib import Path

from agents import Agent, RunContextWrapper, RunHooks, Runner, SQLiteSession, Tool

from eval.simulated_user import UNKNOWN, SimulatedUser
from eval.tracing import Trace
from impl_agents_sdk.findback_agents import (
    Conversation,
    build_agents,
    item_categories,
    make_mcp_server,
    make_model,
)
from policies import MAX_ROUNDS, next_question

# ---------------------------------------------------------------------------
# Section: Settings

ROOT = Path(__file__).resolve().parent.parent

QUESTION_TEXT = {
    "color": "What colour is it?",
    "location": "Where do you think you lost it?",
    "date_lost": "Which day did you lose it?",
    "brand": "Do you know the brand?",
    "category": "What kind of item is it?",
}

MCP_TOOLS = {"search_items", "get_rules", "save_case", "load_case", "submit_claim"}
MAX_TURNS = 6          # model calls per agent run
MAX_SEARCH_ROUNDS = 8  # safety bound on the loop (questions + rejections + 1)


def _to_dict(result: object) -> dict:
    """Turn an MCP tool result (structured content or JSON text) into a dict."""
    if isinstance(result, dict) and not (result.get("type") == "text" and "text" in result):
        return result
    blocks = result if isinstance(result, list) else [result]  # MCP content block(s)
    text = "".join(b.get("text", "") if isinstance(b, dict) else getattr(b, "text", None) or str(b)
                   for b in blocks)
    try:
        parsed = json.loads(text)
        return parsed if isinstance(parsed, dict) else {"result": parsed}
    except (TypeError, json.JSONDecodeError):
        return {"error": text}


# ---------------------------------------------------------------------------
# Section: Tracing

class TraceHooks(RunHooks[Conversation]):
    """Record every MCP tool call in the shared trace (contracts/run_output.md).

    The report_* tools are internal (how an agent hands back its result), so
    they are not counted as tool calls, the same as in the LangGraph version.
    """

    def __init__(self, trace: Trace):
        self.trace = trace
        self.num_calls = 0
        self.last_result: dict[str, dict] = {}

    async def on_tool_start(self, context: RunContextWrapper, agent: Agent, tool: Tool) -> None:
        if tool.name not in MCP_TOOLS:
            return
        try:
            args = json.loads(getattr(context, "tool_arguments", None) or "{}")
        except json.JSONDecodeError:
            args = {"raw": getattr(context, "tool_arguments", "")}
        self.num_calls += 1
        self.trace.tool_call(tool.name, args)

    async def on_tool_end(self, context: RunContextWrapper, agent: Agent, tool: Tool,
                          result: object) -> None:
        if tool.name not in MCP_TOOLS:
            return
        parsed = _to_dict(result)
        self.last_result[tool.name] = parsed
        self.trace.tool_result(tool.name, parsed)


# ---------------------------------------------------------------------------
# Section: The conversation loop

class FindBackRun:
    """One conversation: state, agents and the code loop."""

    def __init__(self, server, user: SimulatedUser, policy: str, trace: Trace):
        categories = item_categories()
        self.user = user
        self.trace = trace
        self.conv = Conversation(user_id=user.case["user_id"], policy=policy,
                                 request_id=f"SDK-{uuid.uuid4().hex[:12]}", categories=categories)
        self.agents = build_agents(make_model(), server, categories)
        self.hooks = TraceHooks(trace)
        # In-session memory of the search agent: it sees its earlier searches,
        # the answers and the rejections of this conversation.
        self.search_memory = SQLiteSession(f"search-{self.conv.request_id}")
        self.questions_asked: list[str] = []
        self.rejected: list[str] = []
        self.candidates: list[dict] = []
        self.tokens = 0
        self.final_item_id: str | None = None
        self.claim_status: str | None = None

    async def _run(self, agent: Agent, message: str, session=None):
        result = await Runner.run(agent, message, context=self.conv, hooks=self.hooks,
                                  max_turns=MAX_TURNS, session=session)
        self.tokens += result.context_wrapper.usage.total_tokens
        return result

    # --- the three agent steps ---------------------------------------------

    async def intake(self, message: str) -> None:
        self.trace.user(message)
        await self._run(self.agents["intake"], message)

    async def search(self) -> None:
        """search_agent searches and judges; returns with conv.consistent_ids set."""
        self.conv.consistent_ids, self.conv.best_item_id = [], None
        self.hooks.last_result.pop("search_items", None)
        payload = {"description": self.conv.description, "clues": self.conv.clues,
                   "rejected_item_ids": self.rejected}
        await self._run(self.agents["search"],
                        "What the student told us so far:\n" + json.dumps(payload, ensure_ascii=False),
                        session=self.search_memory)
        found = self.hooks.last_result.get("search_items", {}).get("items", [])
        if found:  # keep the last list if the agent judged without searching again
            self.candidates = [c for c in found if c["item_id"] not in self.rejected]
        else:
            self.candidates = [c for c in self.candidates if c["item_id"] not in self.rejected]
        # Keep only items that were offered and not rejected (the model could name another one).
        offered = [c["item_id"] for c in self.candidates]
        self.conv.consistent_ids = [i for i in offered if i in self.conv.consistent_ids]
        if self.conv.best_item_id not in self.conv.consistent_ids:
            self.conv.best_item_id = self.conv.consistent_ids[0] if self.conv.consistent_ids else None

    async def close(self, action: str, args: dict) -> None:
        """claim_agent: submit_claim or save_case, then a message to the student."""
        self.hooks.last_result.pop(action, None)
        result = await self._run(self.agents["claim"],
                                 json.dumps({"action": action, "arguments": args}, ensure_ascii=False))
        self.trace.agent(str(result.final_output))
        return self.hooks.last_result.get(action)

    # --- the code loop -----------------------------------------------------

    def confidence(self) -> str:
        n = len(self.conv.consistent_ids)
        return "high" if n == 1 else "medium" if n else "low"

    async def run(self) -> None:
        await self.intake(self.user.opening())
        for _ in range(MAX_SEARCH_ROUNDS):
            await self.search()
            if self.confidence() == "high":
                if await self.present(self.conv.best_item_id):
                    await self.submit()
                    return
                continue  # rejected: judge the remaining candidates
            attribute = None
            if len(self.questions_asked) < MAX_ROUNDS:  # the limit is enforced here as well
                attribute = next_question(self.conv.policy, self.candidates, self.questions_asked)
            if not attribute:
                break
            while attribute and not self.ask(attribute):
                # "I don't remember": nothing new to search with, ask the next one if allowed.
                attribute = (next_question(self.conv.policy, self.candidates, self.questions_asked)
                             if len(self.questions_asked) < MAX_ROUNDS else None)
            if not attribute:
                break
        await self.save()

    def ask(self, attribute: str) -> bool:
        """Ask one clarifying question. Returns True if the answer is a new clue."""
        self.trace.question(attribute, QUESTION_TEXT.get(attribute, f"Can you tell me the {attribute}?"))
        answer = self.user.answer(attribute)
        self.trace.user(answer)
        self.questions_asked.append(attribute)
        if answer == UNKNOWN:
            return False
        self.conv.clues[attribute] = answer
        return True

    async def present(self, item_id: str) -> bool:
        item = next(c for c in self.candidates if c["item_id"] == item_id)
        self.trace.agent(
            f"A likely match is item {item['item_id']}: {item['public_description']}, found at "
            f"{item['location_found']} on {item['date_found']}. Is this yours? If you confirm, "
            f"I will submit a claim and staff will check ownership.")
        if self.user.confirm(item_id):
            self.trace.user("Yes, that's mine. Please submit the claim.")
            self.conv.confirmed_item_id = item_id
            return True
        self.trace.user("No, that's not mine.")
        self.rejected.append(item_id)
        return False

    async def submit(self) -> None:
        item_id = self.conv.confirmed_item_id
        result = await self.close("submit_claim", {
            "request_id": self.conv.request_id, "user_id": self.conv.user_id,
            "item_id": item_id, "verification": dict(self.conv.clues), "confirmed": True})
        self.final_item_id = item_id
        self.claim_status = (result or {}).get("status")

    async def save(self) -> None:
        await self.close("save_case", {"user_id": self.conv.user_id, "case": {
            "description": self.conv.description,
            "known_attributes": self.conv.clues,
            "candidate_ids": [c["item_id"] for c in self.candidates],
            "questions_asked": self.questions_asked,
            "status": "open"}})
        self.final_item_id, self.claim_status = None, None

    def record(self) -> dict:
        """The fields of a run record that the implementation fills in."""
        return {
            "final_item_id": self.final_item_id,
            "claim_status": self.claim_status,
            "questions_asked": self.questions_asked,
            # num_turns: messages from the student, including the opening.
            "num_turns": sum(e["type"] == "user" for e in self.trace.events),
            "num_tool_calls": self.hooks.num_calls,
            "total_tokens": self.tokens,
        }


async def _run_case(case: dict, policy: str, trace: Trace) -> dict:
    async with make_mcp_server() as server:
        run = FindBackRun(server, SimulatedUser(case), policy, trace)
        await run.run()
        return run.record()


def run_case(case: dict, policy: str, trace: Trace) -> dict:
    """Run one conversation for one case under one policy.

    The user side is played by SimulatedUser(case). Every step is recorded in
    trace. Each case gets a fresh MCP server process, so runs do not share
    memory. Returns the fields of a run record listed in contracts/run_output.md.
    """
    return asyncio.run(_run_case(case, policy, trace))


# ---------------------------------------------------------------------------
# Live demo: one case, printed as a conversation.

def print_conversation(trace: Trace, show_results: tuple[str, ...] = ()) -> None:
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
    for path in [ROOT / "eval" / "cases.json", ROOT / "data" / "dev_cases.json"]:
        for case in json.loads(path.read_text(encoding="utf-8")):
            if case["case_id"] == case_id:
                return case
    raise SystemExit(f"case {case_id} not found in eval/cases.json or data/dev_cases.json")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Run one FindBack case with the Agents SDK version.")
    parser.add_argument("case_id", help="e.g. D001 (dev) or E001 (eval)")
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
# Numbers [1]-[4] follow README.md.
# [2] OpenAI Agents SDK. https://github.com/openai/openai-agents-python
