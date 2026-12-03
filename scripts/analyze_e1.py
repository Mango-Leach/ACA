#!/usr/bin/env python3
"""E1 oracle gap: how much do fixed scheduler parameters lose across workload mixes?

For every seed set s and mix m, with WS/HS (higher is better) and MS (lower is better):
  default   = the grid's default arm (spec defaults)
  oracle    = best static arm of the grid for (m, s)           -- in-sample by construction
  global    = arm with the best geometric-mean ratio-to-default over the OTHER 7 mixes
              (leave-one-mix-out, same seed set)               -- out-of-sample
  transfer  = the arm that was oracle for (m, seed 0), evaluated on seeds 1, 2
  rowhit    = stock FRFCFS-RowHit (reference, not an arm)
Gains are reported vs the default arm: WS/HS as +%, MS as % reduction.
Noise = spread of the default arm across seed sets.

Usage: python3 scripts/analyze_e1.py [--grid v1|v2]   (grids are defined in experiments.GRIDS)
Outputs (suffix "" for v1, "_v2" for v2): docs/tables/e1_oracle_gap{sfx}.md,
docs/tables/e1_arms{sfx}.csv, figures/e1_oracle_gap{sfx}.png
"""

import argparse
import csv
import math
import statistics as st

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402

import common as C  # noqa: E402
import experiments as X  # noqa: E402
import metrics as M  # noqa: E402

MIXES = list(C.MIXES_4)
OBJ = {"ws": +1, "hs": +1, "ms": -1}  # +1: higher is better
# set by main() from --grid
GRID, ARMS, DEFAULT, SFX = "v1", [], None, ""


def gain(obj, val, ref):
    """Improvement of val over ref in percent (positive = better)."""
    return 100.0 * (val / ref - 1.0) if OBJ[obj] > 0 else 100.0 * (1.0 - val / ref)


def best_arm(table, obj, mixes, s):
    """Arm with the best geometric-mean ratio-to-default over `mixes`."""
    def score(arm):
        logs = [math.log(table[(m, arm, s)][obj] / table[(m, DEFAULT, s)][obj]) for m in mixes]
        return OBJ[obj] * sum(logs) / len(logs)
    return max(ARMS, key=score)


def main():
    global GRID, ARMS, DEFAULT, SFX
    ap = argparse.ArgumentParser()
    ap.add_argument("--grid", default="v1", choices=sorted(X.GRIDS))
    GRID = ap.parse_args().grid
    ARMS, DEFAULT = list(X.GRIDS[GRID]["arms"]), X.GRIDS[GRID]["default"]
    SFX = "" if GRID == "v1" else f"_{GRID}"

    # ---- load everything ----
    table, base = {}, {}
    for s in X.SEED_SETS:
        for m in MIXES:
            for arm in ARMS:
                table[(m, arm, s)] = M.mix_metrics(M.load(X.arm_out(m, arm, s, GRID)))
            for pol in ("frfcfs", "frfcfs_rowhit"):
                base[(m, pol, s)] = M.mix_metrics(M.load(X.base_out(m, pol, s)))

    with open(C.ROOT / f"docs/tables/e1_arms{SFX}.csv", "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["seed_set", "mix", "arm", "ws", "hs", "ms", "row_hit_rate", "avg_read_latency"])
        for (m, arm, s), r in sorted(table.items(), key=lambda kv: (kv[0][2], kv[0][0], kv[0][1])):
            w.writerow([s, m, arm, f"{r['ws']:.5f}", f"{r['hs']:.5f}", f"{r['ms']:.5f}",
                        f"{r['row_hit_rate']:.5f}", f"{r['avg_read_latency']:.2f}"])

    out = [f"# E1 (grid {GRID}): oracle gap of static parameters\n",
           f"{len(ARMS)} static arms = {X.GRIDS[GRID]['desc']}; other weights at spec defaults. "
           f"Default arm = `{DEFAULT}`. Seed sets {X.SEED_SETS}. N = {C.INSTS:,} insts/core.\n",
           "An oracle arm shown as `(all tied)` means every arm gives the same value for that mix "
           "(the arm name is then meaningless).\n",
           "Gains vs the default arm (WS/HS: +% better; MS: % reduction). `oracle` is in-sample by "
           "construction; `global (LOO)` picks one arm on the other 7 mixes; `transfer` uses the seed-0 "
           "oracle arm on seeds 1-2.\n"]
    summary = {}
    for obj in OBJ:
        out.append(f"\n## Objective: {obj.upper()}\n")
        out.append("| mix | default (s0) | oracle arm (s0) | oracle gain, mean [min,max] over seeds | "
                   "global LOO gain | transfer gain (s1,s2) | FRFCFS-RowHit gain | default spread across seeds |")
        out.append("|---|---|---|---|---|---|---|---|")
        for m in MIXES:
            og, gg, rg, dv = [], [], [], []
            for s in X.SEED_SETS:
                d = table[(m, DEFAULT, s)][obj]
                dv.append(d)
                orc = max(ARMS, key=lambda a: OBJ[obj] * table[(m, a, s)][obj])
                og.append(gain(obj, table[(m, orc, s)][obj], d))
                g_arm = best_arm(table, obj, [x for x in MIXES if x != m], s)
                gg.append(gain(obj, table[(m, g_arm, s)][obj], d))
                rg.append(gain(obj, base[(m, "frfcfs_rowhit", s)][obj], d))
            orc0 = max(ARMS, key=lambda a: OBJ[obj] * table[(m, a, 0)][obj])
            tg = [gain(obj, table[(m, orc0, s)][obj], table[(m, DEFAULT, s)][obj])
                  for s in X.SEED_SETS if s]
            spread = 100.0 * (max(dv) - min(dv)) / st.mean(dv)
            summary[(obj, m)] = dict(oracle=og, glob=gg, rowhit=rg, transfer=tg, spread=spread)
            fmt = lambda xs: f"{st.mean(xs):+.2f}% [{min(xs):+.2f}, {max(xs):+.2f}]"
            tied = len({round(table[(m, a, 0)][obj], 12) for a in ARMS}) == 1
            orc_label = "(all tied)" if tied else f"`{orc0}`"
            out.append(f"| {m} | {table[(m, DEFAULT, 0)][obj]:.3f} | {orc_label} | {fmt(og)} | {fmt(gg)} | "
                       f"{', '.join(f'{x:+.2f}%' for x in tg)} | {fmt(rg)} | {spread:.2f}% |")
        allo = [x for m in MIXES for x in summary[(obj, m)]["oracle"]]
        allg = [x for m in MIXES for x in summary[(obj, m)]["glob"]]
        out.append(f"\n**{obj.upper()} averaged over mixes and seeds:** oracle {st.mean(allo):+.2f}%, "
                   f"global-LOO {st.mean(allg):+.2f}%, oracle minus global = "
                   f"{st.mean(allo) - st.mean(allg):.2f} points (what an ideal per-mix tuner could add).")
        for s in X.SEED_SETS:
            out.append(f"- seed {s}: best in-sample global arm over all 8 mixes = "
                       f"`{best_arm(table, obj, MIXES, s)}`")

    # Which arm wins per mix (seed 0), to see whether the winners differ across mixes at all.
    out.append("\n## Oracle arm per mix and objective (seed sets 0 / 1 / 2)\n")
    out.append("| mix | WS | HS | MS |")
    out.append("|---|---|---|---|")
    for m in MIXES:
        cells = []
        for obj in OBJ:
            cells.append(" / ".join(max(ARMS, key=lambda a: OBJ[obj] * table[(m, a, s)][obj])
                                    for s in X.SEED_SETS))
        out.append(f"| {m} | " + " | ".join(cells) + " |")

    path = C.ROOT / f"docs/tables/e1_oracle_gap{SFX}.md"
    path.write_text("\n".join(out) + "\n")
    print("\n".join(out))
    plot(summary)


def plot(summary):
    # Reference palette (dataviz skill, light mode): first three categorical slots, which
    # validate all-pairs.  Text uses text inks, never series colors.
    series = [("rowhit", "Stock FRFCFS-RowHit", "#257de0"),
              ("glob", "Best global arm (leave-one-mix-out)", "#f47230"),
              ("oracle", "Per-mix oracle arm", "#00b894")]
    txt, txt2, grid = "#191919", "#666666", "#e6e6e6"
    fig, axes = plt.subplots(1, 2, figsize=(13, 4.8), sharey=False)
    width = 0.26
    for ax, obj, title in ((axes[0], "ws", "Weighted speedup gain vs default arm"),
                           (axes[1], "ms", "Max-slowdown reduction vs default arm")):
        xs = range(len(MIXES))
        for k, (key, label, color) in enumerate(series):
            means = [st.mean(summary[(obj, m)][key]) for m in MIXES]
            lo = [means[i] - min(summary[(obj, m)][key]) for i, m in enumerate(MIXES)]
            hi = [max(summary[(obj, m)][key]) - means[i] for i, m in enumerate(MIXES)]
            pos = [x + (k - 1) * width for x in xs]
            ax.bar(pos, means, width * 0.9, color=color, label=label, zorder=2,
                   edgecolor="white", linewidth=1)
            ax.errorbar(pos, means, yerr=[lo, hi], fmt="none", ecolor=txt2, elinewidth=1,
                        capsize=2, zorder=3)
        ax.axhline(0, color=txt2, linewidth=1, zorder=1)
        ax.set_xticks(list(xs))
        ax.set_xticklabels([m.replace("_", "\n") for m in MIXES], fontsize=8, color=txt)
        ax.set_ylabel("% (positive = better)", color=txt2, fontsize=9)
        ax.set_title(title, color=txt, fontsize=11, loc="left")
        ax.grid(axis="y", color=grid, linewidth=0.8, zorder=0)
        for sp in ("top", "right"):
            ax.spines[sp].set_visible(False)
        for sp in ("left", "bottom"):
            ax.spines[sp].set_color(grid)
        ax.tick_params(colors=txt2, labelsize=8)
    handles, labels = axes[0].get_legend_handles_labels()
    fig.legend(handles, labels, frameon=False, fontsize=9, labelcolor=txt, loc="upper center", ncol=3)
    fig.text(0.01, 0.01, f"Grid {GRID}, {len(ARMS)} arms. Bars: mean over 3 trace seed sets; "
             f"whiskers: min-max. Default arm (spec defaults) = {DEFAULT}.",
             fontsize=8, color=txt2)
    fig.tight_layout(rect=(0, 0.04, 1, 0.93))
    C.FIGURES.mkdir(exist_ok=True)
    out = C.FIGURES / f"e1_oracle_gap{SFX}.png"
    fig.savefig(out, dpi=160, facecolor="white")
    print(f"wrote {out}")


if __name__ == "__main__":
    main()
