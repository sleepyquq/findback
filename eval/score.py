# FindBack
# Team: LS, SJ, ZR, AS, ZB
# Package E (ZB, taking over from AS): score evaluation runs and emit the result tables.
#
# Usage:
#   python -m eval.score                          # score all runs in eval/results/
#   python -m eval.score --out eval/results/summary.json

"""Scorer for the evaluation matrix.

Reads one or more run_output jsonl files (contracts/run_output.md), joins each
record with the case's expected result from eval/cases.json, and computes:

  - item_accuracy      : final_item_id == expected.item_id
  - claim_accuracy     : (claim_status == 'submitted') == expected.should_submit_claim
  - avg_questions      : mean number of clarifying questions
  - avg_tool_calls     : mean number of tool calls
  - avg_turns          : mean student turns
  - error_rate         : fraction of records with a non-null error

Results are grouped by policy (and framework when present) and by category.
Writes a JSON summary that feeds score_charts.py and the Results slides.
"""

from __future__ import annotations

import argparse
import json
from collections import defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
RESULTS_DIR = ROOT / "eval" / "results"
CASES_PATH = ROOT / "eval" / "cases.json"


def load_cases() -> dict[str, dict]:
    cases = json.loads(CASES_PATH.read_text(encoding="utf-8"))
    return {c["case_id"]: c for c in cases}


def load_records(results_dir: Path) -> list[dict]:
    records = []
    for path in sorted(results_dir.glob("*.jsonl")):
        for line in path.read_text(encoding="utf-8").splitlines():
            line = line.strip()
            if line:
                records.append(json.loads(line))
    return records


def _metrics(rows: list[dict], cases: dict[str, dict]) -> dict:
    n = len(rows)
    if n == 0:
        return {"n": 0}
    item_ok = 0
    claim_ok = 0
    errors = 0
    q = tc = turns = 0
    for r in rows:
        case = cases.get(r.get("case_id"), {})
        expected = case.get("expected", {})
        if r.get("final_item_id") == expected.get("item_id"):
            item_ok += 1
        submitted = r.get("claim_status") == "submitted"
        if submitted == bool(expected.get("should_submit_claim")):
            claim_ok += 1
        if r.get("error"):
            errors += 1
        q += len(r.get("questions_asked", []))
        tc += r.get("num_tool_calls", 0) or 0
        turns += r.get("num_turns", 0) or 0
    return {
        "n": n,
        "item_accuracy": round(item_ok / n, 4),
        "claim_accuracy": round(claim_ok / n, 4),
        "avg_questions": round(q / n, 3),
        "avg_tool_calls": round(tc / n, 3),
        "avg_turns": round(turns / n, 3),
        "error_rate": round(errors / n, 4),
    }


def score(records: list[dict], cases: dict[str, dict]) -> dict:
    by_policy: dict[str, list[dict]] = defaultdict(list)
    by_policy_category: dict[str, dict[str, list[dict]]] = defaultdict(lambda: defaultdict(list))
    for r in records:
        p = r.get("policy", "?")
        by_policy[p].append(r)
        cat = cases.get(r.get("case_id"), {}).get("category", "?")
        by_policy_category[p][cat].append(r)

    overall = {p: _metrics(rows, cases) for p, rows in sorted(by_policy.items())}
    per_category = {
        p: {cat: _metrics(rows, cases) for cat, rows in sorted(cats.items())}
        for p, cats in sorted(by_policy_category.items())
    }
    return {
        "total_records": len(records),
        "policies": overall,
        "by_category": per_category,
    }


def _print_table(summary: dict) -> None:
    print(f"Scored {summary['total_records']} run records\n")
    hdr = f"{'policy':<8}{'n':>4}{'item_acc':>10}{'claim_acc':>11}{'avg_Q':>8}{'avg_tools':>10}{'err':>7}"
    print(hdr)
    print("-" * len(hdr))
    for p, m in summary["policies"].items():
        print(f"{p:<8}{m['n']:>4}{m['item_accuracy']:>10.0%}{m['claim_accuracy']:>11.0%}"
              f"{m['avg_questions']:>8.2f}{m['avg_tool_calls']:>10.2f}{m['error_rate']:>7.0%}")
    print("\nItem accuracy by category:")
    for p, cats in summary["by_category"].items():
        parts = "  ".join(f"{c}={m['item_accuracy']:.0%}" for c, m in cats.items())
        print(f"  {p}: {parts}")


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--results", default=str(RESULTS_DIR))
    parser.add_argument("--cases", default=str(CASES_PATH))
    parser.add_argument("--out", default=str(RESULTS_DIR / "summary.json"))
    args = parser.parse_args()

    cases = load_cases()
    records = load_records(Path(args.results))
    if not records:
        raise SystemExit(f"no .jsonl run records found in {args.results}")
    summary = score(records, cases)
    summary["source_results_dir"] = str(Path(args.results).relative_to(ROOT))

    out_path = Path(args.out)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(json.dumps(summary, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    _print_table(summary)
    print(f"\nwrote {out_path.relative_to(ROOT)}")


if __name__ == "__main__":
    main()
