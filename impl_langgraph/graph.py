# FindBack
# Team: Liang Shuang, Sheng Jing, Zhou Renhao, An Sichen, Zhou Bofan
# Package C (owner: Zhou Renhao): LangChain / LangGraph implementation (Group 2).

"""The FindBack workflow as a LangGraph state graph [3].

    START -> load_memory -> intake -> search -> match -> decide
    decide --ask------> ask --new clue--> search (at most MAX_ROUNDS questions)
                            --no answer--> decide
    decide --present--> present --confirmed--> submit_claim -> END
                                --rejected---> match  (judge the remaining candidates)
    decide --save-----> save_case -> END         (no supported match: keep the case open)

The graph, not the model, decides what happens next. The model only reads
the student's message (intake) and compares clues with candidates (match);
see brain.py. Which attribute to ask about comes from the shared policy module
(policies.next_question), so both implementations ask the same way.

Rules enforced here:
  - at most MAX_ROUNDS clarifying questions per case, also across sessions
  - a candidate is only shown when the match is "high" confidence;
    otherwise ask, or save an unresolved case (preserve uncertainty)
  - submit_claim only after the student confirmed this exact item,
    with one request_id per conversation (idempotency key)

Print the graph as Mermaid for the architecture diagram:
    python -m impl_langgraph.graph
"""

import uuid
from dataclasses import dataclass
from typing import Any, TypedDict

from langgraph.graph import END, START, StateGraph
from langgraph.runtime import Runtime

from eval.simulated_user import UNKNOWN, SimulatedUser
from eval.tracing import Trace
from impl_langgraph.brain import CLUE_FIELDS
from impl_langgraph.tools import ToolClient
from policies import MAX_ROUNDS, next_question

QUESTION_TEXT = {
    "color": "What colour is it?",
    "location": "Where do you think you lost it?",
    "date_lost": "Which day did you lose it?",
    "brand": "Do you know the brand?",
    "category": "What kind of item is it?",
}

# search_items takes these clues as parameters; other answers go into the query text.
SEARCH_PARAMS = ["category", "color", "location", "date_lost"]


class State(TypedDict, total=False):
    """Shared state of one conversation (short-term memory)."""
    user_id: str
    policy: str                 # "A", "B" or "C"
    opening: str                # the student's first message in this session
    resume: bool                # load the student's open case first (cross-session memory)
    case_id: str | None         # saved case, if any
    description: str            # what the item is, for the search query
    clues: dict[str, str]       # known attributes: color, location, ...
    questions_asked: list[str]  # attributes asked so far, across sessions
    candidates: list[dict]      # latest search_items result, rejected items removed
    rejected: list[str]         # items the student said are not theirs
    best_item_id: str | None
    confidence: str             # "high" / "medium" / "low" from the match step
    next_step: str              # "ask" / "present" / "save", set by decide
    pending_question: str | None
    confirmed: bool
    request_id: str             # idempotency key for submit_claim
    final_item_id: str | None
    claim_status: str | None
    tokens: int


@dataclass
class Deps:
    """Per-conversation objects the nodes use. Passed as LangGraph runtime context."""
    brain: Any                  # LLMBrain or RuleBrain
    tools: ToolClient
    user: SimulatedUser
    trace: Trace
    categories: list[str]


# ---------------------------------------------------------------------------
# Nodes. Each returns only the state fields it changes.

async def load_memory(state: State, runtime: Runtime[Deps]) -> dict:
    """Cross-session memory: restore the student's latest open case."""
    if not state.get("resume"):
        return {}
    saved = await runtime.context.tools.call("load_case", user_id=state["user_id"])
    if not saved.get("case_id"):
        return {}
    case = saved["case"]
    return {
        "case_id": saved["case_id"],
        "description": case.get("description", ""),
        "clues": dict(case.get("known_attributes", {})),
        "questions_asked": list(case.get("questions_asked", [])),
    }


async def intake(state: State, runtime: Runtime[Deps]) -> dict:
    """Read the student's message and merge its clues into what we know."""
    deps = runtime.context
    deps.trace.user(state["opening"])
    extracted, tokens = await deps.brain.extract_clues(state["opening"], deps.categories)
    clues = dict(state.get("clues", {}))
    for field in CLUE_FIELDS:
        value = getattr(extracted, field)
        if value:
            clues[field] = value  # a new statement overrides a restored one
    # Keep a restored description and add the new words, so "they were white"
    # after "earphones" searches for "earphones they were white".
    words = (state.get("description", "") + " " + extracted.description).split()
    return {
        "description": " ".join(dict.fromkeys(words)),
        "clues": clues,
        "tokens": state.get("tokens", 0) + tokens,
    }


async def search(state: State, runtime: Runtime[Deps]) -> dict:
    """Search found items with everything we know."""
    clues = state.get("clues", {})
    extra = [v for k, v in clues.items() if k not in SEARCH_PARAMS]
    query = " ".join([state.get("description", "")] + extra).strip() or state["opening"]
    params = {k: clues.get(k) for k in SEARCH_PARAMS}
    result = await runtime.context.tools.call("search_items", query=query, **params)
    rejected = set(state.get("rejected", []))
    candidates = [c for c in result.get("items", []) if c["item_id"] not in rejected]
    return {"candidates": candidates}


async def match(state: State, runtime: Runtime[Deps]) -> dict:
    """Ask the model which candidate fits and how sure it is."""
    candidates = state.get("candidates", [])
    if not candidates:
        return {"best_item_id": None, "confidence": "low"}
    known = {"description": state.get("description", ""), **state.get("clues", {})}
    result, tokens = await runtime.context.brain.judge(known, candidates)
    return {"best_item_id": result.best_item_id, "confidence": result.confidence,
            "tokens": state.get("tokens", 0) + tokens}


def decide(state: State) -> dict:
    """Routing rule: show a strong match, otherwise ask, otherwise save the case."""
    if state.get("best_item_id") and state.get("confidence") == "high":
        return {"next_step": "present", "pending_question": None}
    asked = state.get("questions_asked", [])
    attribute = None
    if len(asked) < MAX_ROUNDS:  # the two-round limit is enforced here as well as in the policy
        attribute = next_question(state["policy"], state.get("candidates", []), asked)
    if attribute:
        return {"next_step": "ask", "pending_question": attribute}
    return {"next_step": "save", "pending_question": None}


async def ask(state: State, runtime: Runtime[Deps]) -> dict:
    """Ask one clarifying question and store the answer as a clue."""
    deps = runtime.context
    attribute = state["pending_question"]
    deps.trace.question(attribute, QUESTION_TEXT.get(attribute, f"Can you tell me the {attribute}?"))
    answer = deps.user.answer(attribute)
    deps.trace.user(answer)
    clues = dict(state.get("clues", {}))
    if answer != UNKNOWN:
        clues[attribute] = answer
    return {"clues": clues, "questions_asked": state.get("questions_asked", []) + [attribute]}


async def present(state: State, runtime: Runtime[Deps]) -> dict:
    """Show the best candidate and ask the student to confirm it is theirs."""
    deps = runtime.context
    item = next(c for c in state["candidates"] if c["item_id"] == state["best_item_id"])
    deps.trace.agent(
        f"A likely match is item {item['item_id']}: {item['public_description']}, found at "
        f"{item['location_found']} on {item['date_found']}. Is this yours? If you confirm, "
        f"I will submit a claim and staff will check ownership.")
    confirmed = deps.user.confirm(item["item_id"])
    if confirmed:
        deps.trace.user("Yes, that's mine. Please submit the claim.")
        return {"confirmed": True}
    deps.trace.user("No, that's not mine.")
    return {"confirmed": False, "best_item_id": None, "confidence": "low",
            "rejected": state.get("rejected", []) + [item["item_id"]],
            "candidates": [c for c in state["candidates"] if c["item_id"] != item["item_id"]]}


async def submit_claim(state: State, runtime: Runtime[Deps]) -> dict:
    """Submit the confirmed claim; update the saved case if there was one.

    The saved case is only marked "claimed" when the claim went through. If
    submit_claim rejects it, the case stays open with the new clues, so the
    student can still come back to it.
    """
    deps = runtime.context
    item_id = state["best_item_id"]
    result = await deps.tools.call(
        "submit_claim", request_id=state["request_id"], user_id=state["user_id"],
        item_id=item_id, verification=dict(state.get("clues", {})), confirmed=True)
    status = result.get("status")
    accepted = status in ("submitted", "duplicate")
    if accepted:
        deps.trace.agent(f"Your claim {result.get('claim_id')} is submitted. Staff will review it "
                         f"and contact you about pickup.")
    else:
        deps.trace.agent("The claim could not be submitted. Please contact the lost-and-found office.")
    if state.get("case_id"):
        await deps.tools.call("save_case", user_id=state["user_id"], case_id=state["case_id"],
                              case=_case_record(state, status="claimed" if accepted else "open"))
    return {"final_item_id": item_id, "claim_status": status}


async def save_case(state: State, runtime: Runtime[Deps]) -> dict:
    """No supported match: save an unresolved case the student can come back to."""
    deps = runtime.context
    result = await deps.tools.call("save_case", user_id=state["user_id"],
                                   case_id=state.get("case_id"),
                                   case=_case_record(state, status="open"))
    case_id = result.get("case_id")
    deps.trace.agent(f"I could not find an item that clearly matches yet. I saved your case as "
                     f"{case_id}; come back with any new detail and I will search again.")
    return {"case_id": case_id, "final_item_id": None, "claim_status": None}


def _case_record(state: State, status: str) -> dict:
    """The case record format from contracts/tool_schema.md."""
    return {
        "description": state.get("description", ""),
        "known_attributes": state.get("clues", {}),
        "candidate_ids": [c["item_id"] for c in state.get("candidates", [])],
        "questions_asked": state.get("questions_asked", []),
        "status": status,
    }


# ---------------------------------------------------------------------------
# Section: Building the graph

def build_graph():
    g = StateGraph(State, context_schema=Deps)
    for name, node in [("load_memory", load_memory), ("intake", intake), ("search", search),
                       ("match", match), ("decide", decide), ("ask", ask), ("present", present),
                       ("submit_claim", submit_claim), ("save_case", save_case)]:
        g.add_node(name, node)
    g.add_edge(START, "load_memory")
    g.add_edge("load_memory", "intake")
    g.add_edge("intake", "search")
    g.add_edge("search", "match")
    g.add_edge("match", "decide")
    g.add_conditional_edges("decide", lambda s: s["next_step"],
                            {"ask": "ask", "present": "present", "save": "save_case"})
    # A new clue means a new search; "I don't remember" changes nothing, so decide again.
    g.add_conditional_edges("ask", lambda s: "new_clue" if s["pending_question"] in s["clues"] else "no_answer",
                            {"new_clue": "search", "no_answer": "decide"})
    g.add_conditional_edges("present", lambda s: "confirmed" if s["confirmed"] else "rejected",
                            # After "not mine", judge the candidates that are left: each
                            # rejection removes one, so this loop always ends.
                            {"confirmed": "submit_claim", "rejected": "match"})
    g.add_edge("submit_claim", END)
    g.add_edge("save_case", END)
    return g.compile()


graph = build_graph()


def initial_state(user_id: str, policy: str, opening: str, resume: bool = False) -> State:
    return {"user_id": user_id, "policy": policy, "opening": opening, "resume": resume,
            "case_id": None, "description": "", "clues": {}, "questions_asked": [],
            "candidates": [], "rejected": [], "best_item_id": None, "confidence": "low",
            "confirmed": False, "request_id": f"LG-{uuid.uuid4().hex[:12]}",
            "final_item_id": None, "claim_status": None, "tokens": 0}


if __name__ == "__main__":
    print(graph.get_graph().draw_mermaid())

# ---------------------------------------------------------------------------
# References
# Numbers [1]-[4] follow README.md; [5]+ are added by package C.
# [3] LangGraph. https://github.com/langchain-ai/langgraph
