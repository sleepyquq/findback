# FindBack
# Team: Liang Shuang, Sheng Jing, Zhou Renhao, An Sichen, Zhou Bofan
# Package E (Zhou Bofan, taking over from An Sichen): produce the evaluation charts from summary.json.
#
# Usage:
#   python -m eval.score_charts
#   python -m eval.score_charts --summary eval/results/summary.json

"""Render charts for the Results slides from eval/results/summary.json.

English labels are used so the PNGs render on any machine without a CJK font
installed. Captions and explanation live in the docs in Chinese.
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

# ---------------------------------------------------------------------------
# Section: Settings

ROOT = Path(__file__).resolve().parent.parent
RESULTS_DIR = ROOT / "eval" / "results"

# Distinct, colour-blind-friendly palette (matplotlib tab10).
COLORS = {"A": "#4C72B0", "B": "#DD8452", "C": "#55A868"}


def load_summary(path: Path) -> dict:
    return json.loads(path.read_text(encoding="utf-8"))


# ---------------------------------------------------------------------------
# Section: Charts

def chart_accuracy(summary: dict, out_dir: Path) -> Path:
    policies = sorted(summary["policies"])
    item = [summary["policies"][p]["item_accuracy"] * 100 for p in policies]
    claim = [summary["policies"][p]["claim_accuracy"] * 100 for p in policies]
    x = range(len(policies))
    w = 0.35

    fig, ax = plt.subplots(figsize=(7, 4.5))
    b1 = ax.bar([i - w / 2 for i in x], item, w, label="Item ID accuracy",
                color=[COLORS[p] for p in policies])
    b2 = ax.bar([i + w / 2 for i in x], claim, w, label="Claim decision accuracy",
                color=[COLORS[p] for p in policies], hatch="//", alpha=0.85)
    ax.set_ylabel("Accuracy (%)")
    ax.set_ylim(0, 105)
    ax.set_xticks(list(x))
    ax.set_xticklabels([f"Policy {p}" for p in policies])
    ax.set_title("Accuracy by clarification strategy (n=40 cases each)")
    ax.legend(loc="lower right")
    ax.grid(axis="y", linestyle="--", alpha=0.4)
    for bars in (b1, b2):
        for bar in bars:
            ax.text(bar.get_x() + bar.get_width() / 2, bar.get_height() + 1,
                    f"{bar.get_height():.0f}", ha="center", va="bottom", fontsize=9)
    fig.tight_layout()
    path = out_dir / "chart_accuracy.png"
    fig.savefig(path, dpi=150)
    plt.close(fig)
    return path


def chart_efficiency(summary: dict, out_dir: Path) -> Path:
    policies = sorted(summary["policies"])
    questions = [summary["policies"][p]["avg_questions"] for p in policies]
    tools = [summary["policies"][p]["avg_tool_calls"] for p in policies]
    x = range(len(policies))
    w = 0.35

    fig, ax = plt.subplots(figsize=(7, 4.5))
    ax.bar([i - w / 2 for i in x], questions, w, label="Avg clarifying questions",
           color=[COLORS[p] for p in policies])
    ax.bar([i + w / 2 for i in x], tools, w, label="Avg tool calls",
           color=[COLORS[p] for p in policies], hatch="//", alpha=0.85)
    ax.set_ylabel("Count per case")
    ax.set_xticks(list(x))
    ax.set_xticklabels([f"Policy {p}" for p in policies])
    ax.set_title("Efficiency: questions and tool calls per case")
    ax.legend(loc="upper left")
    ax.grid(axis="y", linestyle="--", alpha=0.4)
    fig.tight_layout()
    path = out_dir / "chart_efficiency.png"
    fig.savefig(path, dpi=150)
    plt.close(fig)
    return path


def chart_by_category(summary: dict, out_dir: Path) -> Path:
    policies = sorted(summary["by_category"])
    categories = sorted({c for p in policies for c in summary["by_category"][p]})
    x = range(len(categories))
    w = 0.8 / max(len(policies), 1)

    fig, ax = plt.subplots(figsize=(8, 4.8))
    for idx, p in enumerate(policies):
        vals = [summary["by_category"][p].get(c, {}).get("item_accuracy", 0) * 100
                for c in categories]
        ax.bar([i - 0.4 + idx * w + w / 2 for i in x], vals, w,
               label=f"Policy {p}", color=COLORS.get(p))
    ax.set_ylabel("Item ID accuracy (%)")
    ax.set_ylim(0, 105)
    ax.set_xticks(list(x))
    ax.set_xticklabels(categories)
    ax.set_title("Accuracy by case category and strategy")
    ax.legend(loc="lower right")
    ax.grid(axis="y", linestyle="--", alpha=0.4)
    fig.tight_layout()
    path = out_dir / "chart_by_category.png"
    fig.savefig(path, dpi=150)
    plt.close(fig)
    return path


FRAMEWORK_COLORS = {"langgraph": "#4C72B0", "agents_sdk": "#DD8452"}


def chart_frameworks(summary: dict, out_dir: Path) -> Path | None:
    """Claim accuracy and tokens per policy, one bar per framework."""
    groups = summary.get("frameworks", {})
    if not groups:
        return None
    frameworks = sorted(groups)
    policies = sorted({p for fw in frameworks for p in groups[fw]["policies"]})
    w = 0.8 / max(len(frameworks), 1)
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(10, 4))
    for idx, fw in enumerate(frameworks):
        xs = [i - 0.4 + idx * w + w / 2 for i in range(len(policies))]
        rows = [groups[fw]["policies"].get(p, {}) for p in policies]
        color = FRAMEWORK_COLORS.get(fw)
        ax1.bar(xs, [m.get("claim_accuracy", 0) * 100 for m in rows], w, label=fw, color=color)
        ax2.bar(xs, [m.get("avg_tokens", 0) for m in rows], w, label=fw, color=color)
    for ax, label, title in ((ax1, "Claim-decision accuracy (%)", "Accuracy by framework"),
                             (ax2, "Tokens per conversation", "Cost by framework")):
        ax.set_xticks(range(len(policies)))
        ax.set_xticklabels([f"Policy {p}" for p in policies])
        ax.set_ylabel(label)
        ax.set_title(title)
        ax.grid(axis="y", linestyle="--", alpha=0.4)
    ax1.set_ylim(0, 105)
    ax1.legend(loc="lower right")
    fig.tight_layout()
    path = out_dir / "chart_frameworks.png"
    fig.savefig(path, dpi=150)
    plt.close(fig)
    return path


# ---------------------------------------------------------------------------
# Section: Command line

def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--summary", default=str(RESULTS_DIR / "summary.json"))
    parser.add_argument("--out", default=str(RESULTS_DIR))
    args = parser.parse_args()

    summary = load_summary(Path(args.summary))
    out_dir = Path(args.out)
    out_dir.mkdir(parents=True, exist_ok=True)
    for fn in (chart_accuracy, chart_efficiency, chart_by_category, chart_frameworks):
        path = fn(summary, out_dir)
        if path is not None:
            print(f"wrote {path}")


if __name__ == "__main__":
    main()

# ---------------------------------------------------------------------------
# References
# Numbers follow README.md.
# [7] matplotlib. https://matplotlib.org
