# FindBack
# Team: Liang Shuang, Sheng Jing, Zhou Renhao, An Sichen, Zhou Bofan
# Package E (Zhou Bofan, taking over from An Sichen): run every case under every condition and save run records.
#
# Usage:
#   python -m eval.run_eval --framework reference --policies A B C --repeats 1
#   python -m eval.run_eval --framework agents_sdk --policies A B C --repeats 3
#   python -m eval.run_eval --framework langgraph --cases data/dev_cases.json --repeats 1

"""Eval runner. Output format: contracts/run_output.md

Use --framework reference for a deterministic, no-API-key run over the full
matrix. Scoring and charts live in eval/score.py.
"""

import argparse
import json
from datetime import date
from pathlib import Path

from eval.tracing import Trace

# ---------------------------------------------------------------------------
# Section: Runners

ROOT = Path(__file__).resolve().parent.parent


def fake_run_case(case: dict, policy: str, trace: Trace) -> dict:
    """Fake implementation so the eval pipeline can be tested before B and C are ready."""
    trace.user(case["opening"])
    return {"final_item_id": case.get("target_item_id"), "claim_status": "submitted",
            "questions_asked": [], "num_turns": 1, "num_tool_calls": 0, "total_tokens": 0}


def get_runner(framework: str):
    if framework == "fake":
        return fake_run_case
    if framework == "reference":
        from eval.reference_runner import run_case
        return run_case
    if framework == "agents_sdk":
        from impl_agents_sdk.runner import run_case
        return run_case
    if framework == "langgraph":
        from impl_langgraph.runner import run_case
        return run_case
    raise ValueError(f"unknown framework: {framework}")


# ---------------------------------------------------------------------------
# Section: Command line

def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--framework", required=True, choices=["fake", "reference", "agents_sdk", "langgraph"])
    parser.add_argument("--policies", nargs="+", default=["A", "B", "C"])
    parser.add_argument("--repeats", type=int, default=3)
    parser.add_argument("--cases", default=str(ROOT / "eval" / "cases.json"))
    args = parser.parse_args()

    cases = json.loads(Path(args.cases).read_text(encoding="utf-8"))
    run_case = get_runner(args.framework)
    out_dir = ROOT / "eval" / "results"
    out_dir.mkdir(exist_ok=True)

    for policy in args.policies:
        run_id = f"{date.today()}_{args.framework}_{policy}"
        out_path = out_dir / f"{run_id}.jsonl"
        with open(out_path, "w", encoding="utf-8") as f:
            for case in cases:
                for repeat in range(1, args.repeats + 1):
                    trace = Trace()
                    record = {"run_id": run_id, "framework": args.framework, "policy": policy,
                              "case_id": case["case_id"], "repeat": repeat, "error": None}
                    try:
                        record.update(run_case(case, policy, trace))
                    except Exception as e:  # keep going; failures are counted in the results
                        record["error"] = f"{type(e).__name__}: {e}"
                    record["latency_s"] = trace.elapsed()
                    record["trace"] = trace.events
                    f.write(json.dumps(record, ensure_ascii=False) + "\n")
        print(f"wrote {out_path}")


if __name__ == "__main__":
    main()

# ---------------------------------------------------------------------------
# References
# Numbers follow README.md.
# [5] FindBack project proposal, BSAI408-02.
# [13] Python standard library documentation. https://docs.python.org/3/library/
