# FindBack
# Team: Liang Shuang, Sheng Jing, Zhou Renhao, An Sichen, Zhou Bofan
# Package D (owner: Zhou Bofan): save_case, load_case, submit_claim.
# Interface: contracts/tool_schema.md

"""Persistent case memory and privacy-preserving claim submission.

Runtime state is stored as JSON under ``mcp_server/state/`` (ignored by Git).
Set ``FINDBACK_STATE_DIR`` to use another directory, which is useful for tests.
Set ``FINDBACK_STRICT_VERIFICATION=1`` to also require a hidden-detail answer
before a claim is submitted; by default ownership is checked by staff.
Only claim metadata is persisted: raw verification answers and hidden item
attributes are never written to the claim store or returned to the caller.
"""

from __future__ import annotations

import json
import os
import re
import tempfile
import threading
from copy import deepcopy
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from mcp_server.search_tools import load_items

# ---------------------------------------------------------------------------
# Section: State storage

_DEFAULT_STATE_DIR = Path(__file__).resolve().parent / "state"
_LOCK = threading.RLock()
_PRIVATE_CASE_KEYS = {
    "hidden_details", "student_id", "student_id_last4", "email", "phone",
    "password", "ssn", "passport", "name_initials",
}


def _strict_verification() -> bool:
    return os.getenv("FINDBACK_STRICT_VERIFICATION", "").strip().lower() in {"1", "true", "yes"}


def _now() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def _state_dir() -> Path:
    configured = os.getenv("FINDBACK_STATE_DIR")
    return Path(configured).expanduser() if configured else _DEFAULT_STATE_DIR


def _read_store(filename: str) -> dict:
    path = _state_dir() / filename
    if not path.exists():
        return {}
    try:
        with path.open("r", encoding="utf-8") as handle:
            payload = json.load(handle)
    except (OSError, json.JSONDecodeError) as exc:
        raise RuntimeError("persistent state could not be read") from exc
    if not isinstance(payload, dict):
        raise RuntimeError("persistent state has an invalid format")
    return payload


def _write_store(filename: str, payload: dict) -> None:
    directory = _state_dir()
    directory.mkdir(parents=True, exist_ok=True)
    destination = directory / filename
    temporary_path = None
    try:
        with tempfile.NamedTemporaryFile(
            mode="w", encoding="utf-8", newline="\n", dir=directory,
            prefix=f".{filename}.", suffix=".tmp", delete=False,
        ) as handle:
            temporary_path = Path(handle.name)
            json.dump(payload, handle, ensure_ascii=False, indent=2)
            handle.write("\n")
            handle.flush()
            os.fsync(handle.fileno())
        os.replace(temporary_path, destination)
    finally:
        if temporary_path is not None and temporary_path.exists():
            temporary_path.unlink(missing_ok=True)


# ---------------------------------------------------------------------------
# Section: Validation

def _clean_identifier(value: Any, field: str) -> str:
    if not isinstance(value, str) or not value.strip():
        raise ValueError(f"{field} is required")
    cleaned = value.strip()
    if len(cleaned) > 128:
        raise ValueError(f"{field} is too long")
    return cleaned


def _normalise_case(case: Any) -> dict:
    """Validate the agreed case shape and remove obvious personal fields."""
    if not isinstance(case, dict):
        raise ValueError("case must be an object")

    description = case.get("description", "")
    if not isinstance(description, str):
        raise ValueError("case.description must be a string")

    known = case.get("known_attributes", {})
    if not isinstance(known, dict):
        raise ValueError("case.known_attributes must be an object")
    safe_known = {}
    for key, value in known.items():
        if not isinstance(key, str) or key.strip().casefold() in _PRIVATE_CASE_KEYS:
            continue
        if isinstance(value, (str, int, float, bool)) or value is None:
            text_value = value.strip() if isinstance(value, str) else value
            if text_value is None or text_value == "":
                continue
            safe_known[key.strip()] = text_value

    candidate_ids = case.get("candidate_ids", [])
    questions_asked = case.get("questions_asked", [])
    if not isinstance(candidate_ids, list) or not all(isinstance(x, str) for x in candidate_ids):
        raise ValueError("case.candidate_ids must be a list of strings")
    if not isinstance(questions_asked, list) or not all(isinstance(x, str) for x in questions_asked):
        raise ValueError("case.questions_asked must be a list of strings")
    status = case.get("status", "open")
    if status not in {"open", "claimed", "closed"}:
        raise ValueError("case.status must be open, claimed or closed")

    return {
        "description": description.strip()[:1000],
        "known_attributes": safe_known,
        "candidate_ids": candidate_ids[:100],
        "questions_asked": questions_asked[:20],
        "status": status,
    }


def _error(message: str) -> dict:
    return {"error": message}


# ---------------------------------------------------------------------------
# Section: save_case and load_case

def save_case(user_id: str, case: dict, case_id: str | None = None) -> dict:
    """Persist a case, preserving owner isolation and stable case IDs."""
    try:
        owner = _clean_identifier(user_id, "user_id")
        safe_case = _normalise_case(case)
        requested_id = _clean_identifier(case_id, "case_id") if case_id else None
        if requested_id and not re.fullmatch(r"[A-Za-z0-9_-]{1,128}", requested_id):
            return _error("case_id contains unsupported characters")

        with _LOCK:
            cases = _read_store("cases.json")
            if requested_id:
                existing = cases.get(requested_id)
                if existing and existing.get("user_id") != owner:
                    return _error("case_id is not available")
                identifier = requested_id
            else:
                numbers = [
                    int(match.group(1))
                    for key in cases
                    if (match := re.fullmatch(r"C(\d+)", key))
                ]
                identifier = f"C{max(numbers, default=0) + 1:04d}"
                while identifier in cases:
                    identifier = f"C{int(identifier[1:]) + 1:04d}"

            old = cases.get(identifier, {})
            cases[identifier] = {
                "user_id": owner,
                "case": safe_case,
                "created_at": old.get("created_at", _now()),
                "updated_at": _now(),
            }
            _write_store("cases.json", cases)
        return {"case_id": identifier}
    except (ValueError, RuntimeError, OSError, TypeError) as exc:
        return _error(str(exc) if isinstance(exc, ValueError) else "case could not be saved")


def load_case(user_id: str, case_id: str | None = None) -> dict:
    """Load one owned case or the user's most recently updated open case."""
    try:
        owner = _clean_identifier(user_id, "user_id")
        with _LOCK:
            cases = _read_store("cases.json")
        if case_id:
            record = cases.get(case_id)
            if not record or record.get("user_id") != owner:
                return {"case_id": None}
            return {"case_id": case_id, "case": deepcopy(record.get("case", {}))}

        owned_open = [
            (record.get("updated_at", ""), cid, record)
            for cid, record in cases.items()
            if record.get("user_id") == owner
            and isinstance(record.get("case"), dict)
            and record["case"].get("status") == "open"
        ]
        if not owned_open:
            return {"case_id": None}
        _, latest_id, latest = max(owned_open, key=lambda row: (row[0], row[1]))
        return {"case_id": latest_id, "case": deepcopy(latest["case"])}
    except (ValueError, RuntimeError, OSError, TypeError):
        return {"case_id": None}


# ---------------------------------------------------------------------------
# Section: submit_claim

def _normalise_answer(value: Any) -> str | None:
    if value is None or isinstance(value, (dict, list, bool)):
        return None
    text = str(value).strip().casefold()
    return text or None


def _next_claim_id(claims: dict) -> str:
    numbers = []
    for record in claims.values():
        if not isinstance(record, dict):
            continue
        match = re.fullmatch(r"CL(\d+)", str(record.get("claim_id", "")))
        if match:
            numbers.append(int(match.group(1)))
    return f"CL{max(numbers, default=0) + 1:04d}"


def submit_claim(request_id: str, user_id: str, item_id: str,
                 verification: dict, confirmed: bool) -> dict:
    """Validate and persist a confirmed claim without disclosing private data.

    By default, as in contracts/tool_schema.md, a confirmed claim for an
    existing, unclaimed item is submitted and staff check ownership at pickup.
    In strict mode (FINDBACK_STRICT_VERIFICATION=1), at least one supplied
    answer must also match a hidden verification field of the item, compared
    case-insensitively after trimming. The answers are never persisted and
    never included in the response.
    """
    try:
        request = _clean_identifier(request_id, "request_id")
        owner = _clean_identifier(user_id, "user_id")
        item = _clean_identifier(item_id, "item_id")
        if not isinstance(confirmed, bool):
            return {"status": "rejected", "claim_id": None, "reason": "confirmed must be a boolean"}
        if not confirmed:
            return {"status": "needs_confirmation", "claim_id": None,
                    "reason": "user has not confirmed"}
        if not isinstance(verification, dict):
            return {"status": "rejected", "claim_id": None, "reason": "verification failed"}

        with _LOCK:
            claims = _read_store("claims.json")
            prior = claims.get(request)
            if prior:
                # Reusing an idempotency key for another user/item is not a
                # valid retry and must not reveal another user's claim ID.
                if prior.get("user_id") == owner and prior.get("item_id") == item:
                    return {"status": "duplicate", "claim_id": prior.get("claim_id"), "reason": None}
                return {"status": "rejected", "claim_id": None,
                        "reason": "request_id has already been used"}

            try:
                item_record = next((row for row in load_items() if row.get("item_id") == item), None)
            except (OSError, ValueError, TypeError):
                return {"status": "rejected", "claim_id": None,
                        "reason": "item catalogue is unavailable"}
            if item_record is None:
                return {"status": "rejected", "claim_id": None, "reason": "item not found"}
            if item_record.get("status") != "unclaimed":
                return {"status": "rejected", "claim_id": None,
                        "reason": "item is not available"}

            if _strict_verification():
                hidden = item_record.get("hidden_details")
                if not isinstance(hidden, dict) or not hidden:
                    return {"status": "rejected", "claim_id": None, "reason": "verification failed"}
                verified = any(
                    key in hidden
                    and (provided := _normalise_answer(answer)) is not None
                    and (expected := _normalise_answer(hidden.get(key))) is not None
                    and provided == expected
                    for key, answer in verification.items()
                    if isinstance(key, str)
                )
                if not verified:
                    # Deliberately do not say which key/value was incorrect.
                    return {"status": "rejected", "claim_id": None, "reason": "verification failed"}

            claim_id = _next_claim_id(claims)
            claims[request] = {
                "user_id": owner,
                "item_id": item,
                "claim_id": claim_id,
                "status": "submitted",
                "created_at": _now(),
            }
            _write_store("claims.json", claims)
        return {"status": "submitted", "claim_id": claim_id, "reason": None}
    except ValueError as exc:
        return {"status": "rejected", "claim_id": None, "reason": str(exc)}
    except (RuntimeError, OSError, TypeError):
        return {"status": "rejected", "claim_id": None, "reason": "claim could not be submitted"}

# ---------------------------------------------------------------------------
# References
# Numbers follow README.md.
# [1] Model Context Protocol, Python SDK. https://github.com/modelcontextprotocol/python-sdk
# [13] Python standard library documentation. https://docs.python.org/3/library/
