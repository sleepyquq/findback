# FindBack
# Team: LS, SJ, ZR, AS, ZB
# Package D (owner: ZB): save_case, load_case, submit_claim.
# Interface: contracts/tool_schema.md

"""Case memory and claim submission.

This is a minimal placeholder so the other packages can run end to end:
state lives in memory and every confirmed claim is accepted.
TODO(ZB): persist state under mcp_server/state/, validate the item
and the verification answers, deduplicate by request_id, filter private data.
"""

cases: dict[str, dict] = {}   # case_id -> {"user_id": ..., "case": {...}}
claims: dict[str, dict] = {}  # request_id -> result returned for that request


def save_case(user_id: str, case: dict, case_id: str | None = None) -> dict:
    case_id = case_id or f"C{len(cases) + 1:04d}"
    cases[case_id] = {"user_id": user_id, "case": case}
    return {"case_id": case_id}


def load_case(user_id: str, case_id: str | None = None) -> dict:
    if case_id:
        record = cases.get(case_id)
        if record and record["user_id"] == user_id:
            return {"case_id": case_id, "case": record["case"]}
        return {"case_id": None}
    for cid in reversed(list(cases)):
        record = cases[cid]
        if record["user_id"] == user_id and record["case"].get("status") == "open":
            return {"case_id": cid, "case": record["case"]}
    return {"case_id": None}


def submit_claim(request_id: str, user_id: str, item_id: str,
                 verification: dict, confirmed: bool) -> dict:
    if not confirmed:
        return {"status": "needs_confirmation", "claim_id": None,
                "reason": "user has not confirmed"}
    # TODO(ZB): duplicate check, item validation, verification check.
    result = {"status": "submitted", "claim_id": f"CL{len(claims) + 1:04d}", "reason": None}
    claims[request_id] = result
    return result
