"""Step D: main comparison of FR-FCFS, BLISS and AdaptiveQoS variants on the 8 mixes x 3 seed sets.

Policies (all parameters fixed by the project spec; none tuned on these mixes):
  frfcfs     Ramulator stock FRFCFS (oldest ready first)
  bliss      simplified BLISS (threshold 4, clear every 10000 cycles), src/bliss.cpp
  aqos       AdaptiveQoS, scoring only (w_slow 0)
  aqos_win   ablation: priority windows + estimator on, slowdown term off
  aqos_slow  AdaptiveQoS + slowdown term (w_slow 2.0)

Writes docs/tables/stepd_main.md and figures/stepd_{ws,ms,pareto,ablation}.png.
Run: python3 scripts/report_main.py
"""

import statistics as st

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

import common as C
import experiments as E
import metrics as M

POLICIES = ("frfcfs", "bliss", "aqos", "aqos_win", "aqos_slow")
LABEL = {"frfcfs": "FR-FCFS", "bliss": "BLISS", "aqos": "AQoS scoring only",
         "aqos_win": "AQoS + windows only", "aqos_slow": "AQoS + slowdown"}
COLOR = {"frfcfs": "#257de0", "bliss": "#f47230", "aqos": "#00b894", "aqos_win": "#f2a600",
         "aqos_slow": "#ee7fac"}  # fixed categorical order; validated with dataviz validate_palette.js
INK, INK2, GRID, AXIS = "#191919", "#666666", "#e6e6e6", "#999999"
METRICS = ("ws", "ms", "hs", "row_hit_rate", "avg_read_latency")


def load_all():
    """data[policy][mix] = list of mix_metrics dicts, one per seed set."""
    return {p: {mix: [M.mix_metrics(M.load(E.main_out(mix, p, ss))) for ss in E.SEED_SETS]
                for mix in C.MIXES_4} for p in POLICIES}


def vals(data, p, mix, key):
    return [m[key] for m in data[p][mix]]


def overall(data, p, key):
    """Mean over mixes, per seed set -> list of 3 numbers (one per seed set)."""
    return [st.mean(data[p][mix][i][key] for mix in C.MIXES_4) for i in range(len(E.SEED_SETS))]


def cell(v, nd):
    return f"{st.mean(v):.{nd}f} ±{(max(v) - min(v)) / 2:.{nd}f}"


def table(data):
    nd = {"ws": 3, "ms": 2, "hs": 3, "row_hit_rate": 3, "avg_read_latency": 0}
    out = ["# Step D: main comparison", "",
           f"8 mixes x seed sets {E.SEED_SETS}, {C.INSTS:,} instructions per core, 4 cores, DDR4-2400, "
           "1 channel. Cells: mean over the 3 seed sets ± half the min..max range. "
           "WS / HS: higher is better. MS (max slowdown) and read latency (controller cycles): lower is better.",
           "No parameter of any policy was tuned on these mixes (all values are the project-spec values).", "",
           "## Mean over all 8 mixes", "",
           "| policy | WS | MS | HS | row-hit | read latency |", "|---|---|---|---|---|---|"]
    for p in POLICIES:
        out.append(f"| {LABEL[p]} | " + " | ".join(cell(overall(data, p, k), nd[k]) for k in METRICS) + " |")
    out += ["", "Here ± is the range over seed sets of the 8-mix mean.", "",
            "## Per mix", "",
            "| mix | policy | WS | MS | HS | row-hit | read latency |", "|---|---|---|---|---|---|---|"]
    for mix in C.MIXES_4:
        for p in POLICIES:
            out.append(f"| {mix} | {LABEL[p]} | " +
                       " | ".join(cell(vals(data, p, mix, k), nd[k]) for k in METRICS) + " |")
    out += ["", "## Wins per (mix, seed) pair versus FR-FCFS", "",
            "| policy | higher WS | lower MS | both |", "|---|---|---|---|"]
    for p in POLICIES[1:]:
        w = m = b = 0
        for mix in C.MIXES_4:
            for f, x in zip(data["frfcfs"][mix], data[p][mix]):
                w += x["ws"] > f["ws"]; m += x["ms"] < f["ms"]; b += x["ws"] > f["ws"] and x["ms"] < f["ms"]
        out.append(f"| {LABEL[p]} | {w}/24 | {m}/24 | {b}/24 |")
    out += ["", "## AQoS + slowdown versus BLISS, per (mix, seed) pair", ""]
    w = m = 0
    for mix in C.MIXES_4:
        for b_, s_ in zip(data["bliss"][mix], data["aqos_slow"][mix]):
            w += s_["ws"] > b_["ws"]; m += s_["ms"] < b_["ms"]
    out.append(f"AQoS + slowdown has higher WS than BLISS in {w}/24 pairs and lower MS in {m}/24.")
    return out


def style(ax):
    ax.grid(axis="y", color=GRID, lw=0.8); ax.set_axisbelow(True)
    for sp in ("top", "right"):
        ax.spines[sp].set_visible(False)
    for sp in ("left", "bottom"):
        ax.spines[sp].set_color(AXIS)
    ax.tick_params(colors=INK2)


def bars(data, key, ylabel, title, path, ref=None):
    mixes = list(C.MIXES_4) + ["mean"]
    fig, ax = plt.subplots(figsize=(12, 4.4))
    n, w = len(POLICIES), 0.16
    x = np.arange(len(mixes))
    for i, p in enumerate(POLICIES):
        series = [vals(data, p, mix, key) for mix in C.MIXES_4] + [overall(data, p, key)]
        mean = [st.mean(v) for v in series]
        lo = [st.mean(v) - min(v) for v in series]; hi = [max(v) - st.mean(v) for v in series]
        ax.bar(x + (i - (n - 1) / 2) * w, mean, w * 0.88, color=COLOR[p], label=LABEL[p],
               yerr=[lo, hi], error_kw=dict(ecolor=INK2, lw=0.8, capsize=0))
    ax.axvline(len(C.MIXES_4) - 0.5, color=AXIS, lw=0.8, ls=":")
    ax.set_xticks(x, [m.replace("_", "\n") for m in mixes], color=INK2)
    ax.set_ylabel(ylabel, color=INK2)
    if ref is not None:
        ax.set_ylim(bottom=ref)
    ax.set_title(title, loc="left", color=INK, fontsize=11)
    style(ax)
    fig.legend(*ax.get_legend_handles_labels(), loc="upper center", ncol=n, frameon=False,
               bbox_to_anchor=(0.5, 0.995), fontsize=9)
    fig.tight_layout(rect=(0, 0, 1, 0.93))
    fig.savefig(path, dpi=150); plt.close(fig)


def pareto(data, path):
    panels = list(C.MIXES_4) + ["mean of 8 mixes"]
    fig, axes = plt.subplots(3, 3, figsize=(11, 10))
    for ax, mix in zip(axes.flat, panels):
        for p in POLICIES:
            if mix in C.MIXES_4:
                ws, ms = vals(data, p, mix, "ws"), vals(data, p, mix, "ms")
            else:
                ws, ms = overall(data, p, "ws"), overall(data, p, "ms")
            ax.scatter(ws, ms, s=14, color=COLOR[p], alpha=0.35, edgecolors="none")
            ax.scatter([st.mean(ws)], [st.mean(ms)], s=60, color=COLOR[p], edgecolors="white", linewidths=1.5,
                       label=LABEL[p], zorder=3)
        ax.set_title(mix, loc="left", fontsize=10, color=INK)
        ax.grid(color=GRID, lw=0.8); ax.set_axisbelow(True)
        for sp in ("top", "right"):
            ax.spines[sp].set_visible(False)
        for sp in ("left", "bottom"):
            ax.spines[sp].set_color(AXIS)
        ax.tick_params(colors=INK2, labelsize=8)
        ax.margins(0.15)
    for ax in axes[-1]:
        ax.set_xlabel("weighted speedup (higher is better) →", color=INK2, fontsize=9)
    for ax in axes[:, 0]:
        ax.set_ylabel("max slowdown (lower is better) ↓", color=INK2, fontsize=9)
    fig.legend(*axes.flat[-1].get_legend_handles_labels(), loc="upper center", ncol=5, frameon=False, fontsize=9)
    fig.suptitle("WS vs max slowdown: big dot = mean of 3 seed sets, small dots = single seeds; "
                 "best corner is bottom-right", y=0.955, fontsize=10, color=INK2)
    fig.tight_layout(rect=(0, 0, 1, 0.94))
    fig.savefig(path, dpi=150); plt.close(fig)


def ablation(data, path):
    """Change vs AQoS scoring only, in %: windows only, and + slowdown term (two separate charts)."""
    mixes = list(C.MIXES_4) + ["mean"]
    fig, axes = plt.subplots(1, 2, figsize=(12, 4.2))
    for ax, key, title in ((axes[0], "ws", "Weighted speedup change vs scoring only (%, higher is better)"),
                           (axes[1], "ms", "Max slowdown change vs scoring only (%, lower is better)")):
        x = np.arange(len(mixes)); w = 0.36
        for i, p in enumerate(("aqos_win", "aqos_slow")):
            d = []
            for mix in C.MIXES_4:
                d.append(st.mean(100 * (b[key] / a[key] - 1) for a, b in zip(data["aqos"][mix], data[p][mix])))
            d.append(st.mean(d))
            ax.bar(x + (i - 0.5) * w, d, w * 0.9, color=COLOR[p], label=LABEL[p])
        ax.axhline(0, color=AXIS, lw=0.8)
        ax.axvline(len(C.MIXES_4) - 0.5, color=AXIS, lw=0.8, ls=":")
        ax.set_xticks(x, [m.replace("_", "\n") for m in mixes], fontsize=8)
        ax.set_title(title, loc="left", fontsize=10, color=INK)
        style(ax)
    fig.legend(*axes[0].get_legend_handles_labels(), loc="upper center", ncol=2, frameon=False, fontsize=9)
    fig.tight_layout(rect=(0, 0, 1, 0.92))
    fig.savefig(path, dpi=150); plt.close(fig)


def main():
    data = load_all()
    out = table(data)
    (C.ROOT / "docs/tables/stepd_main.md").write_text("\n".join(out) + "\n")
    print("\n".join(out[:20]))
    print("\n".join(out[-8:]))
    bars(data, "ws", "weighted speedup", "Weighted speedup (higher is better); whiskers = min..max over 3 seed sets",
         C.FIGURES / "stepd_ws.png", ref=1.0)
    bars(data, "ms", "max slowdown", "Max slowdown (lower is better); whiskers = min..max over 3 seed sets",
         C.FIGURES / "stepd_ms.png", ref=1.0)
    pareto(data, C.FIGURES / "stepd_pareto.png")
    ablation(data, C.FIGURES / "stepd_ablation.png")
    print("figures written")


if __name__ == "__main__":
    main()
