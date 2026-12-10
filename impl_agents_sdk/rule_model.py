# FindBack
# Team: Liang Shuang, Sheng Jing, Zhou Renhao, An Sichen, Zhou Bofan
# Package B (owner: Sheng Jing): OpenAI Agents SDK implementation (Group 1).

"""Keyword stand-in for the chat model. Development only.

Set FINDBACK_BRAIN=rules to run the whole Agents SDK pipeline (MCP server,
tool filter, guardrail, hooks, sessions, trace) without an API key. It
implements the SDK's Model interface and answers each agent with the tool
call that agent is expected to make. It costs no tokens. Never use it for
the reported evaluation.
"""

import json
import uuid

from agents import ModelResponse, Usage
from agents.models.interface import Model
from agents.testing import assistant_message, function_call

# ---------------------------------------------------------------------------
# Section: Keyword rules

SYNONYMS = {
    "earbuds": "earphones", "earbud": "earphones", "earphones": "earphones",
    "headphones": "earphones", "airpods": "earphones",
    "card": "card", "id": "card", "bottle": "bottle", "umbrella": "umbrella",
}
COLORS = ["white", "black", "blue", "red", "green", "yellow", "pink", "grey", "gray",
          "silver", "purple", "orange", "brown"]


def _text(item) -> str:
    content = item.get("content", "")
    if isinstance(content, list):
        return "".join(c.get("text", "") for c in content if isinstance(c, dict))
    return str(content)


def _last_user_text(items: list) -> str:
    for item in reversed(items):
        if isinstance(item, dict) and item.get("role") == "user":
            return _text(item)
    return ""


def _output_text(output) -> str:
    """A tool output as the model sees it: a string or a list of content parts."""
    if isinstance(output, list):
        return "".join(p.get("text", "") for p in output if isinstance(p, dict))
    return str(output or "")


def _json_in(text: str) -> dict:
    start = text.find("{")
    return json.loads(text[start:]) if start >= 0 else {}


# ---------------------------------------------------------------------------
# Section: Model interface

class RuleModel(Model):
    async def get_response(self, system_instructions, input, model_settings, tools,
                           output_schema, handoffs, tracing, *, previous_response_id=None,
                           conversation_id=None, prompt=None) -> ModelResponse:
        items = [{"role": "user", "content": input}] if isinstance(input, str) else list(input)
        names = {t.name for t in tools}
        last = items[-1] if items else {}
        after_tool = isinstance(last, dict) and last.get("type") == "function_call_output"

        if "report_clues" in names:
            output = [self._call("report_clues", self._clues(_last_user_text(items)))]
        elif "report_match" in names:
            payload = _json_in(_last_user_text(items))
            if after_tool:
                output = [self._call("report_match", self._judge(payload, _output_text(last.get("output"))))]
            else:
                clues = payload.get("clues", {})
                args = {"query": payload.get("description") or "item"}
                args.update({k: clues[k] for k in ("category", "color", "location", "date_lost")
                             if clues.get(k)})
                output = [self._call("search_items", args)]
        else:  # claim agent
            if after_tool:
                text = _output_text(last.get("output"))
                try:
                    result = _json_in(text)
                except json.JSONDecodeError:  # e.g. the guardrail's refusal message
                    result = {}
                if result.get("claim_id"):
                    reply = f"Claim {result['claim_id']}: {result.get('status')}."
                elif result.get("case_id"):
                    reply = f"Case {result['case_id']} saved."
                else:
                    reply = f"Could not complete the action: {text}"
                output = [assistant_message(reply)]
            else:
                action = _json_in(_last_user_text(items))
                output = [self._call(action["action"], action["arguments"])]
        return ModelResponse(output=output, usage=Usage(), response_id=None)

    async def stream_response(self, *args, **kwargs):
        raise NotImplementedError("RuleModel does not stream")

    @staticmethod
    def _call(name: str, args: dict):
        return function_call(name, args, call_id=f"call_{uuid.uuid4().hex[:8]}")

    @staticmethod
    def _clues(message: str) -> dict:
        words = [w.strip(".,!?;:'\"") for w in message.lower().split()]
        noun = next((w for w in words if w in SYNONYMS), "")
        color = next((w for w in words if w in COLORS), None)
        return {"description": " ".join(x for x in [color, noun] if x),
                "category": SYNONYMS.get(noun), "color": color}

    @staticmethod
    def _judge(payload: dict, output) -> dict:
        result = _json_in(output)
        clues, rejected = payload.get("clues", {}), payload.get("rejected_item_ids", [])

        def conflicts(item: dict) -> bool:
            for clue, fld in [("color", "color"), ("brand", "brand"), ("category", "category")]:
                if clues.get(clue) and item.get(fld) and clues[clue].lower() != item[fld].lower():
                    return True
            where, found = (clues.get("location") or "").lower(), item["location_found"].lower()
            return bool(where) and where not in found and found not in where

        fitting = [i["item_id"] for i in result.get("items", [])
                   if i["item_id"] not in rejected and not conflicts(i)]
        return {"consistent_item_ids": fitting, "best_item_id": fitting[0] if fitting else None,
                "reason": f"{len(fitting)} candidate(s) fit the clues"}

# ---------------------------------------------------------------------------
# References
# Numbers follow README.md.
# [2] OpenAI Agents SDK. https://github.com/openai/openai-agents-python
