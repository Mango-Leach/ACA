"""Step C: accuracy of AdaptiveQoS's slowdown estimator against measured slowdown.

Measured slowdown of core k = IPC_alone_k / IPC_shared_k (IPC_alone: single-core FR-FCFS run of
the same trace).  Runs: results/main/[seed<k>/]<mix>__aqos_slow.json (8 mixes x 3 seed sets).

Estimates compared (all read from the same runs' scheduler stats):
  spec       mean over epochs of the EMA estimate actually used by the scheduler
  cum        (sum served_alone / sum demand_alone) / (sum served_shared / sum demand_shared),
             whole run, clamped to [1, 16]   -- simpler: no per-epoch ratio, no EMA
  cum+alpha  1 + alpha * (cum - 1), alpha = fraction of shared cycles with >= 1 pending read
             (cores that rarely wait for memory should not be slowed down much)
The last two are computed offline from the totals; they are evaluated, not used for scheduling.

Writes docs/tables/stepc_estimator.md and figures/stepc_estimator_scatter.png.
Run: python3 scripts/validate_estimator.py
"""

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

import common as C
import experiments as E
import metrics as M

EPOCH, WIN, SMAX = 50000, 1000, 16.0
VARIANTS = ("spec", "cum", "cum+alpha")
COLORS = {"spec": "#257de0", "cum": "#f47230", "cum+alpha": "#00b894"}


def collect():
    rows = []
    for ss in E.SEED_SETS:
        for mix in C.MIXES_4:
            r = M.load(E.main_out(mix, "aqos_slow", ss))
            m = M.mix_metrics(r)
            s = r["stats"]["memory_system"]["controller"]["scheduler"]
            assert s["slow_estimator_active"] == 1
            shared_cyc = s["slow_epochs"] * (EPOCH - WIN)
            for k, tid in enumerate(m["traces"]):
                ra = s["slow_served_alone"][k] / max(1, s["slow_demand_alone"][k])
                rs = s["slow_served_shared"][k] / max(1, s["slow_demand_shared"][k])
                cum = min(max(ra / rs if rs > 0 else SMAX, 1.0), SMAX)
                alpha = s["slow_demand_shared"][k] / shared_cyc
                rows.append(dict(seed=ss, mix=mix, core=k, arch=tid.rsplit("_c", 1)[0],
                                 meas=m["slowdowns"][k], alpha=alpha,
                                 spec=s["slow_est_mean"][k], cum=cum, **{"cum+alpha": 1 + alpha * (cum - 1)}))
    return rows


def summary(rows, v):
    meas = np.array([r["meas"] for r in rows]); est = np.array([r[v] for r in rows])
    err = (est - meas) / meas
    hit = 0
    for i in range(0, len(rows), 4):
        hit += int(np.argmax(est[i:i + 4]) == np.argmax(meas[i:i + 4]))
    return 100 * np.mean(np.abs(err)), 100 * np.mean(err), np.corrcoef(est, meas)[0, 1], hit, len(rows) // 4


def main():
    rows = collect()
    out = ["# Step C: slowdown estimator accuracy", "",
           "Measured slowdown = IPC_alone / IPC_shared. 8 mixes x 3 seed sets x 4 cores = "
           f"{len(rows)} points, from the AdaptiveQoS + slowdown runs (w_slow 2.0, epoch 50000, "
           "window 1000, EMA 0.5, clamp [1,16]; fixed, not tuned).", "",
           "| estimate | mean abs error | mean signed error | Pearson r | most-slowed core identified |",
           "|---|---|---|---|---|"]
    for v in VARIANTS:
        mape, bias, corr, hit, n = summary(rows, v)
        out.append(f"| {v} | {mape:.1f}% | {bias:+.1f}% | {corr:+.2f} | {hit}/{n} |")
    out += ["", "`spec` is the estimator the scheduler used. `cum` and `cum+alpha` are simpler / corrected "
            "variants computed offline from the same runs' counters (see script docstring).", "",
            "## Per core (mean over 3 seed sets)", "",
            "| mix | core | trace | measured | spec | cum | cum+alpha | alpha |", "|---|---|---|---|---|---|---|---|"]
    for mix in C.MIXES_4:
        for k in range(4):
            rr = [r for r in rows if r["mix"] == mix and r["core"] == k]
            mean = lambda key: np.mean([r[key] for r in rr])
            out.append(f"| {mix} | {k} | {rr[0]['arch']} | {mean('meas'):.2f} | {mean('spec'):.2f} | "
                       f"{mean('cum'):.2f} | {mean('cum+alpha'):.2f} | {mean('alpha'):.2f} |")
    (C.ROOT / "docs/tables/stepc_estimator.md").write_text("\n".join(out) + "\n")
    print("\n".join(out))

    plt.rcParams.update({"font.size": 10, "text.color": "#191919", "axes.labelcolor": "#191919",
                         "xtick.color": "#666666", "ytick.color": "#666666"})
    fig, ax = plt.subplots(figsize=(6.2, 5.6))
    lim = (1.0, max(max(r[v] for r in rows for v in VARIANTS), max(r["meas"] for r in rows)) * 1.05)
    ax.plot(lim, lim, color="#666666", lw=1, ls="--", zorder=1)
    ax.text(lim[1] * 0.97, lim[1] * 0.97, "estimate = measured", ha="right", va="top", color="#666666", fontsize=9,
            rotation=45, rotation_mode="anchor", transform_rotates_text=True)
    for v in VARIANTS:
        mape, _, corr, _, _ = summary(rows, v)
        ax.scatter([r["meas"] for r in rows], [r[v] for r in rows], s=22, color=COLORS[v], alpha=0.75,
                   edgecolors="white", linewidths=0.5, label=f"{v}  (error {mape:.0f}%, r = {corr:+.2f})", zorder=2)
    ax.set_xlim(lim); ax.set_ylim(lim)
    ax.set_xlabel("measured slowdown (IPC alone / IPC shared)")
    ax.set_ylabel("estimated slowdown")
    ax.set_title("Slowdown estimator vs measured (96 core-runs)", loc="left", fontsize=11)
    ax.grid(color="#e6e6e6", lw=0.8); ax.set_axisbelow(True)
    for sp in ("top", "right"):
        ax.spines[sp].set_visible(False)
    for sp in ("left", "bottom"):
        ax.spines[sp].set_color("#999999")
    ax.legend(frameon=False, loc="upper left", fontsize=9)
    fig.tight_layout()
    path = C.FIGURES / "stepc_estimator_scatter.png"
    fig.savefig(path, dpi=150)
    print("wrote", path)


if __name__ == "__main__":
    main()
