# FindBack
# Team: Liang Shuang, Sheng Jing, Zhou Renhao, An Sichen, Zhou Bofan
# Package C (owner: Zhou Renhao): failure analysis from run records and traces.

"""Find the failed runs and say why they failed, from the traces.

    python -m impl_langgraph.failure_analysis                       # all files in eval/results/
    python -m impl_langgraph.failure_analysis eval/results/<run_id>.jsonl
    python -m impl_langgraph.failure_analysis --out docs/failure_analysis.md

Works on the run records of both implementations (contracts/run_output.md);
it only reads the trace, so it does not depend on either framework.

A run is correct when it matches the case's "expected" block
(contracts/case_format.md):
  should_submit_claim true  -> claim_status "submitted" for expected item_id
  should_submit_claim false -> no submitted claim

Failure tags follow the failure list in the proposal (slide 16), plus the
ones that show up in a two-round clarification workflow. One failed run can
have several tags; the first tag is the main cause.

  error              the run crashed (record["error"] is set)
  retrieval_miss     the target item never appeared in any search_items result
  unsupported_claim  a claim was submitted for the wrong item, or when no item should be claimed
  duplicate_claim    submit_claim was called more than once, or returned "duplicate"
  repeated_question  the same attribute was asked twice, or the student had already given it
  found_not_claimed  the target was among the candidates, but no claim was made
                     (rounds used up / policy A asks nothing / confidence too low)
  no_confirmation    submit_claim returned needs_confirmation or rejected
"""

import argparse
import json
from collections import Counter, defaultdict
from pathlib import Path

# ---------------------------------------------------------------------------
# Section: Inputs

ROOT = Path(__file__).resolve().parent.parent
CASE_FILES = [ROOT / "eval" / "cases.json", ROOT / "data" / "dev_cases.json",
              ROOT / "impl_langgraph" / "test_cases.json"]

TAG_TEXT = {
    "error": "Run crashed",
    "retrieval_miss": "Correct item never reached the candidates",
    "unsupported_claim": "Claim without supporting evidence (wrong item / no item)",
    "duplicate_claim": "Claim submitted twice",
    "repeated_question": "Repeated or already-answered question",
    "found_not_claimed": "Correct item found but not claimed",
    "no_confirmation": "Claim refused by submit_claim",
    "other": "Other (read the trace)",
}


def load_cases(extra: list[Path]) -> dict[str, dict]:
    cases = {}
    for path in CASE_FILES + extra:
        if path.exists():
            for case in json.loads(path.read_text(encoding="utf-8")):
                cases[case["case_id"]] = case
    return cases


def load_records(paths: list[Path]) -> list[dict]:
    records = []
    for path in paths:
        with open(path, encoding="utf-8") as f:
            records += [json.loads(line) for line in f if line.strip()]
    return records


# ---------------------------------------------------------------------------
# Section: Failure tags

def is_correct(record: dict, case: dict) -> bool:
    expected = case.get("expected", {})
    submitted = record.get("claim_status") == "submitted"
    if expected.get("should_submit_claim"):
        return submitted and record.get("final_item_id") == expected.get("item_id")
    return not submitted


def tags_for(record: dict, case: dict) -> list[str]:
    """Why did this run fail? Read from the trace."""
    trace = record.get("trace") or []
    target = case.get("target_item_id")
    expected = case.get("expected", {})
    tags = []

    if record.get("error"):
        tags.append("error")

    seen_ids = {item.get("item_id")
                for e in trace if e["type"] == "tool_result" and e.get("name") == "search_items"
                for item in (e.get("result") or {}).get("items", [])}
    submits = [e for e in trace if e["type"] == "tool_call" and e.get("name") == "submit_claim"]
    status = record.get("claim_status")

    if status == "submitted" and (not expected.get("should_submit_claim")
                                  or record.get("final_item_id") != expected.get("item_id")):
        tags.append("unsupported_claim")
    if target and target not in seen_ids:
        tags.append("retrieval_miss")
    if len(submits) > 1 or status == "duplicate":
        tags.append("duplicate_claim")

    asked = record.get("questions_asked") or []
    opening = case.get("opening", "").lower()
    bank = case.get("answer_bank", {})
    already_given = [a for a in asked if str(bank.get(a, "")).lower() and str(bank[a]).lower() in opening]
    if len(asked) != len(set(asked)) or already_given:
        tags.append("repeated_question")

    if status in ("needs_confirmation", "rejected"):
        tags.append("no_confirmation")
    if (expected.get("should_submit_claim") and target in seen_ids
            and status != "submitted" and "error" not in tags):
        tags.append("found_not_claimed")
    return tags or ["other"]


def conversation(record: dict) -> list[str]:
    """Short readable form of the trace: what was said and which tools ran."""
    lines = []
    for e in record.get("trace") or []:
        if e["type"] == "user":
            lines.append(f"student: {e['content']}")
        elif e["type"] == "question":
            lines.append(f"agent asks [{e['attribute']}]: {e['content']}")
        elif e["type"] == "agent":
            lines.append(f"agent: {e['content'][:160]}")
        elif e["type"] == "tool_call":
            lines.append(f"  -> {e['name']}({json.dumps(e.get('args', {}), ensure_ascii=False)[:120]})")
        elif e["type"] == "tool_result" and e.get("name") == "search_items":
            ids = [i.get("item_id") for i in (e.get("result") or {}).get("items", [])]
            lines.append(f"  <- candidates {ids}")
    return lines


# ---------------------------------------------------------------------------
# Section: Report

def analyse(records: list[dict], cases: dict[str, dict]) -> str:
    out = ["# Failure analysis", "", "Team: LS, SJ, ZR, AS, ZB", ""]
    groups = defaultdict(list)
    for r in records:
        groups[(r.get("framework"), r.get("policy"))].append(r)

    missing = sorted({r["case_id"] for r in records if r["case_id"] not in cases})
    if missing:
        out += [f"Cases not found in any case file, skipped: {', '.join(missing)}", ""]

    failures = []
    out += ["## Overview", "",
            "| Framework | Policy | Runs | Correct | Failed | Main causes |",
            "|---|---|---|---|---|---|"]
    for (framework, policy), runs in sorted(groups.items(), key=lambda kv: tuple(map(str, kv[0]))):
        runs = [r for r in runs if r["case_id"] in cases]
        failed = []
        for r in runs:
            case = cases[r["case_id"]]
            if not is_correct(r, case):
                tags = tags_for(r, case)
                failed.append((r, case, tags))
        failures += failed
        causes = Counter(tags[0] for _, _, tags in failed)
        cause_text = ", ".join(f"{t} {n}" for t, n in causes.most_common()) or "-"
        out.append(f"| {framework} | {policy} | {len(runs)} | {len(runs) - len(failed)} | "
                   f"{len(failed)} | {cause_text} |")

    out += ["", "## Failures by cause", "",
            "Main cause = first tag. A run can also carry other tags.", "",
            "| Cause | Meaning | Runs (main cause) | Runs (any tag) |", "|---|---|---|---|"]
    main = Counter(tags[0] for _, _, tags in failures)
    anytag = Counter(t for _, _, tags in failures for t in set(tags))
    for tag, text in TAG_TEXT.items():
        if anytag[tag]:
            out.append(f"| {tag} | {text} | {main[tag]} | {anytag[tag]} |")

    by_category = Counter((case.get("category"), tags[0]) for _, case, tags in failures)
    if by_category:
        out += ["", "## Failures by case category", "", "| Category | Cause | Runs |", "|---|---|---|"]
        for (category, tag), n in sorted(by_category.items(), key=lambda kv: (str(kv[0][0]), -kv[1])):
            out.append(f"| {category} | {tag} | {n} |")

    out += ["", "## Failed runs", ""]
    for r, case, tags in failures:
        out += [f"### {r.get('framework')} / {r.get('policy')} / {r['case_id']} / repeat {r.get('repeat')}",
                "",
                f"- category: {case.get('category')}; expected: {case.get('expected')}",
                f"- got: final_item_id={r.get('final_item_id')}, claim_status={r.get('claim_status')}, "
                f"questions={r.get('questions_asked')}",
                f"- tags: {', '.join(tags)}"]
        if r.get("error"):
            out.append(f"- error: {r['error']}")
        out += ["", "```"] + conversation(r) + ["```", ""]
    if not failures:
        out.append("No failed runs.")
    return "\n".join(out) + "\n"


# ---------------------------------------------------------------------------
# Section: Command line

def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("files", nargs="*", help="run files (.jsonl); default: all in eval/results/")
    parser.add_argument("--cases", nargs="*", default=[], help="extra case files")
    parser.add_argument("--out", help="write the report to this Markdown file")
    args = parser.parse_args()

    paths = [Path(p) for p in args.files] or sorted((ROOT / "eval" / "results").glob("*.jsonl"))
    if not paths:
        raise SystemExit("no run files found in eval/results/")
    report = analyse(load_records(paths), load_cases([Path(p) for p in args.cases]))
    if args.out:
        Path(args.out).write_text(report, encoding="utf-8")
        print(f"wrote {args.out}")
    else:
        print(report)


if __name__ == "__main__":
    main()


# ---------------------------------------------------------------------------
# References
# Numbers [1]-[4] follow README.md; [5]+ are added by package C.
# Failure list based on the FindBack proposal, slide 16 (team document).
