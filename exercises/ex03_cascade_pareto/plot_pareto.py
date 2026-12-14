"""Vẽ đường Pareto của cascade từ kết quả quét ngưỡng."""

import argparse
import csv
from pathlib import Path

import matplotlib.pyplot as plt
from matplotlib.ticker import MultipleLocator, PercentFormatter, StrMethodFormatter

from cascade import choose_threshold, generate_eval_dataset, large_only, pareto_frontier

GATE = 0.90


def read_results(path):
    with path.open(encoding="utf-8", newline="") as source:
        return [
            {key: float(row[key]) for key in ("threshold", "cost_per_resolved", "resolution_rate")}
            for row in csv.DictReader(source)
        ]


def draw(results, output):
    baseline = large_only(generate_eval_dataset())
    best = choose_threshold(results, GATE)
    if best is None:
        raise ValueError("The CSV has no threshold meeting the 90% gate")

    fig, ax = plt.subplots(figsize=(8.5, 5.2), layout="constrained")
    ax.set_title("Chi phí và tỷ lệ giải quyết theo ngưỡng cascade",
                 loc="left", fontsize=15, fontweight="bold", pad=14)
    ax.set_xlabel("Chi phí trên mỗi ticket agent giải quyết (USD)")
    ax.set_ylabel("Tỷ lệ ticket agent giải quyết")
    ax.set(xlim=(0.0, 0.0096), ylim=(0.79, 1.00))
    ax.xaxis.set_major_locator(MultipleLocator(0.002))
    ax.xaxis.set_major_formatter(StrMethodFormatter("{x:.3f}"))
    ax.yaxis.set_major_locator(MultipleLocator(0.05))
    ax.yaxis.set_major_formatter(PercentFormatter(xmax=1, decimals=0))
    ax.grid(axis="y", color="#e5e7eb")
    ax.spines[["right", "top"]].set_visible(False)
    ax.set_axisbelow(True)

    frontier = pareto_frontier(results)
    points = list(dict.fromkeys((row["cost_per_resolved"], row["resolution_rate"]) for row in frontier))
    ax.plot(*zip(*points), marker="o", markersize=5, color="#2363b3",
            linewidth=1.8, label="Đường Pareto của cascade")
    ax.axhline(GATE, linestyle="--", linewidth=1.3, color="#687586", label="Gate 90%")

    best_xy = best["cost_per_resolved"], best["resolution_rate"]
    base_xy = baseline["cost_per_resolved"], baseline["resolution_rate"]
    ax.scatter(*best_xy, s=76, color="#087d59", edgecolor="white", zorder=4)
    ax.scatter(*base_xy, marker="D", s=46, color="#ac5a20", edgecolor="white", zorder=4)
    ax.annotate(f"Ngưỡng {best['threshold']:.1f} · {best['resolution_rate']:.1%}\n"
                f"${best['cost_per_resolved']:.5f} mỗi ticket",
                best_xy, xytext=(22, 15), textcoords="offset points", color="#075a43",
                arrowprops={"arrowstyle": "-", "color": "#087d59"})
    ax.annotate(f"Sonnet-only · {baseline['resolution_rate']:.1%}\n"
                f"${baseline['cost_per_resolved']:.5f} mỗi ticket",
                base_xy, xytext=(-14, -28), textcoords="offset points", ha="right", va="top",
                color="#864316", arrowprops={"arrowstyle": "-", "color": "#ac5a20"})
    ax.legend(loc="lower right", frameon=False)
    fig.savefig(output, dpi=200, facecolor="white")
    plt.close(fig)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("csv", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    draw(read_results(args.csv), args.output)
