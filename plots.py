"""plots.py - Make the report figures.

Figure 0 is a static diagram of the two fetch paths. Figures 1-3
come from results/cache_sweep.csv. Figure 1 shows the decode
counts of both runners against the loop limit, on a log scale,
which is where the difference is clearest. Figure 2 shows the
wall time of both runners. Figure 3 shows the speedup.
"""

import csv
import os

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

HERE = os.path.dirname(os.path.abspath(__file__))
SRC = os.path.join(HERE, "results", "cache_sweep.csv")
OUT = os.path.join(HERE, "plots")


def _box(ax, x, y, w, h, text, color="#eef2f7"):
    """Draw a labeled rounded box centered at (x, y)."""
    from matplotlib.patches import FancyBboxPatch
    box = FancyBboxPatch((x - w / 2, y - h / 2), w, h,
                         boxstyle="round,pad=0.02,rounding_size=0.08",
                         linewidth=1.2, edgecolor="#333333",
                         facecolor=color)
    ax.add_patch(box)
    ax.text(x, y, text, ha="center", va="center", fontsize=8.5)


def _arrow(ax, p0, p1, label=None, label_offset=(0, 0.06)):
    ax.annotate("", xy=p1, xytext=p0,
                arrowprops=dict(arrowstyle="-|>", color="#333333",
                                lw=1.2))
    if label:
        ax.text((p0[0] + p1[0]) / 2 + label_offset[0],
                (p0[1] + p1[1]) / 2 + label_offset[1],
                label, fontsize=7.5, ha="center", color="#555555")


def draw_runners():
    """Figure 0. The fetch path of each runner, side by side."""
    fig, (axl, axr) = plt.subplots(1, 2, figsize=(8.6, 4.4))
    for ax in (axl, axr):
        ax.set_xlim(0, 1)
        ax.set_ylim(0, 1)
        ax.axis("off")

    # Left panel, the naive runner.
    axl.set_title("Naive runner", fontsize=10, fontweight="bold")
    _box(axl, 0.5, 0.90, 0.62, 0.10, "Fetch instruction at pc")
    _box(axl, 0.5, 0.66, 0.62, 0.10, "Translate the block\nfrom scratch",
         color="#fbe4e4")
    _box(axl, 0.5, 0.42, 0.62, 0.10, "Execute one instruction")
    _arrow(axl, (0.5, 0.85), (0.5, 0.71))
    _arrow(axl, (0.5, 0.61), (0.5, 0.47))
    _arrow(axl, (0.20, 0.42), (0.20, 0.90),
           label="next fetch", label_offset=(-0.11, 0))
    axl.text(0.5, 0.22, "the translate step repeats on every\nfetch, even when the block is unchanged",
             ha="center", fontsize=8, style="italic", color="#8a2b2b")

    # Right panel, the cached runner.
    axr.set_title("Cached runner", fontsize=10, fontweight="bold")
    _box(axr, 0.5, 0.90, 0.62, 0.10, "Fetch instruction at pc")
    _box(axr, 0.5, 0.68, 0.52, 0.10, "Lookup pc in the cache")
    _box(axr, 0.27, 0.42, 0.40, 0.12, "Hit\nuse the block",
         color="#e6f2e6")
    _box(axr, 0.73, 0.42, 0.44, 0.12, "Miss\ntranslate and store",
         color="#fbe4e4")
    _box(axr, 0.5, 0.18, 0.62, 0.10, "Execute one instruction")
    _arrow(axr, (0.5, 0.85), (0.5, 0.73))
    _arrow(axr, (0.38, 0.63), (0.27, 0.48), label="hit",
           label_offset=(-0.07, 0.02))
    _arrow(axr, (0.62, 0.63), (0.73, 0.48), label="miss",
           label_offset=(0.07, 0.02))
    _arrow(axr, (0.27, 0.36), (0.42, 0.23))
    _arrow(axr, (0.73, 0.36), (0.58, 0.23))
    axr.text(0.5, 0.03, "each program counter is translated once",
             ha="center", fontsize=8, style="italic", color="#2b5d2b")

    fig.tight_layout()
    fig.savefig(os.path.join(OUT, "fig0_runners.png"), dpi=150)
    plt.close(fig)


def load():
    with open(SRC) as f:
        rows = list(csv.DictReader(f))
    for r in rows:
        for k in ("limit", "fetches", "naive_decodes", "cached_decodes"):
            r[k] = int(r[k])
        for k in ("naive_time_ms", "cached_time_ms", "speedup"):
            r[k] = float(r[k])
    return rows


def main():
    rows = load()
    os.makedirs(OUT, exist_ok=True)
    draw_runners()
    limits = [r["limit"] for r in rows]

    fig, ax = plt.subplots(figsize=(7, 4.2))
    ax.plot(limits, [r["naive_decodes"] for r in rows],
            marker="o", label="naive (re-translate every fetch)")
    ax.plot(limits, [r["cached_decodes"] for r in rows],
            marker="s", label="cached (translate once per block)")
    ax.set_xscale("log")
    ax.set_yscale("log")
    ax.set_xlabel("loop limit")
    ax.set_ylabel("instructions decoded")
    ax.set_title("Decode count grows with the loop in the naive runner")
    ax.legend()
    ax.grid(True, which="both", alpha=0.3)
    fig.tight_layout()
    fig.savefig(os.path.join(OUT, "fig1_decodes.png"), dpi=150)
    plt.close(fig)

    fig, ax = plt.subplots(figsize=(7, 4.2))
    ax.plot(limits, [r["naive_time_ms"] for r in rows],
            marker="o", label="naive")
    ax.plot(limits, [r["cached_time_ms"] for r in rows],
            marker="s", label="cached")
    ax.set_xscale("log")
    ax.set_yscale("log")
    ax.set_xlabel("loop limit")
    ax.set_ylabel("wall time, ms")
    ax.set_title("Wall time of both runners over the loop limit")
    ax.legend()
    ax.grid(True, which="both", alpha=0.3)
    fig.tight_layout()
    fig.savefig(os.path.join(OUT, "fig2_wall_time.png"), dpi=150)
    plt.close(fig)

    fig, ax = plt.subplots(figsize=(7, 4.2))
    ax.plot(limits, [r["speedup"] for r in rows], marker="^")
    ax.axhline(1.0, color="gray", linestyle="--", alpha=0.6)
    ax.set_xscale("log")
    ax.set_xlabel("loop limit")
    ax.set_ylabel("speedup, x")
    ax.set_title("Speedup of the cached runner over the naive runner")
    ax.grid(True, which="both", alpha=0.3)
    fig.tight_layout()
    fig.savefig(os.path.join(OUT, "fig3_speedup.png"), dpi=150)
    plt.close(fig)

    print("wrote figures to", OUT)


if __name__ == "__main__":
    main()
