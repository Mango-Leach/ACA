"""Step B report: simplified BLISS vs FR-FCFS on the 8 mixes x 3 seed sets.

Writes docs/tables/stepb_bliss.md (WS / MS / HS / row-hit / latency, mean and min..max over
seed sets) and docs/tables/stepb_blacklist.md (per-core fraction of cycles blacklisted, seed 0).
Run: python3 scripts/report_stepb.py
"""

import statistics as st

import common as C
import experiments as E
import metrics as M

POLICIES = ("frfcfs", "bliss")


def sched_stats(run):
    return run["stats"]["memory_system"]["controller"]["scheduler"]


def fmt(vals, nd=3):
    m = st.mean(vals)
    return f"{m:.{nd}f} ({min(vals):.{nd}f}..{max(vals):.{nd}f})"


def main():
    rows, bl_rows = [], []
    agg = {p: {"ws": [], "ms": [], "hs": []} for p in POLICIES}
    wins = {"ws": 0, "ms": 0, "n": 0}
    for mix in C.MIXES_4:
        per = {p: [M.mix_metrics(M.load(E.main_out(mix, p, ss))) for ss in E.SEED_SETS] for p in POLICIES}
        for p in POLICIES:
            for k in ("ws", "ms", "hs"):
                agg[p][k] += [m[k] for m in per[p]]
        for f, b in zip(per["frfcfs"], per["bliss"]):
            wins["n"] += 1
            wins["ws"] += b["ws"] > f["ws"]
            wins["ms"] += b["ms"] < f["ms"]
        dws = [100 * (b["ws"] / f["ws"] - 1) for f, b in zip(per["frfcfs"], per["bliss"])]
        dms = [100 * (b["ms"] / f["ms"] - 1) for f, b in zip(per["frfcfs"], per["bliss"])]
        rows.append(f"| {mix} | {fmt([m['ws'] for m in per['frfcfs']])} | {fmt([m['ws'] for m in per['bliss']])} "
                    f"| {st.mean(dws):+.1f}% | {fmt([m['ms'] for m in per['frfcfs']], 2)} "
                    f"| {fmt([m['ms'] for m in per['bliss']], 2)} | {st.mean(dms):+.1f}% "
                    f"| {st.mean(m['row_hit_rate'] for m in per['frfcfs']):.3f} / "
                    f"{st.mean(m['row_hit_rate'] for m in per['bliss']):.3f} "
                    f"| {st.mean(m['avg_read_latency'] for m in per['frfcfs']):.0f} / "
                    f"{st.mean(m['avg_read_latency'] for m in per['bliss']):.0f} |")
        # blacklist diagnostics, seed set 0
        run = M.load(E.main_out(mix, "bliss", 0))
        s, cyc = sched_stats(run), run["derived"]["ctrl_cycles"]
        n = len(run["meta"]["traces"])
        frac = [s[f"blacklisted_cycles_core_{k}"] / cyc for k in range(n)]
        first = [s[f"first_blacklisted_core_{k}"] for k in range(n)]
        tids = [t["id"].rsplit("_c", 1)[0] for t in run["meta"]["traces"]]
        bl_rows.append(f"| {mix} | " + " | ".join(f"{t}: {fr:.2f} ({fb})" for t, fr, fb in zip(tids, frac, first))
                       + f" | {s['blacklist_clears']} |")

    out = ["# Step B: simplified BLISS vs FR-FCFS",
           "",
           f"8 mixes x seed sets {E.SEED_SETS}, {C.INSTS:,} instructions/core. Cells: mean (min..max) over "
           "seed sets. Delta columns = mean of per-seed relative change of BLISS vs FR-FCFS "
           "(WS: higher is better; MS: lower is better). IPC_alone from single-core FR-FCFS runs of the same seed set.",
           "BLISS parameters: blacklist_threshold 4, clear_interval 10000 (fixed by the project spec, not tuned).",
           "",
           "| mix | WS FR-FCFS | WS BLISS | dWS | MS FR-FCFS | MS BLISS | dMS | row-hit F / B | read lat F / B (cyc) |",
           "|---|---|---|---|---|---|---|---|---|", *rows,
           "",
           f"Geomean-free summary over all {wins['n']} (mix, seed) pairs: BLISS has higher WS in {wins['ws']}, "
           f"lower MS in {wins['ms']}.",
           f"Mean WS FR-FCFS {st.mean(agg['frfcfs']['ws']):.3f}, BLISS {st.mean(agg['bliss']['ws']):.3f}; "
           f"mean MS FR-FCFS {st.mean(agg['frfcfs']['ms']):.3f}, BLISS {st.mean(agg['bliss']['ms']):.3f}; "
           f"mean HS FR-FCFS {st.mean(agg['frfcfs']['hs']):.3f}, BLISS {st.mean(agg['bliss']['hs']):.3f}.",
           "",
           "## Blacklist diagnostics (seed set 0)",
           "",
           "Per core: fraction of controller cycles spent blacklisted (in parentheses: number of clear "
           "intervals in which this core was the first to be blacklisted).",
           "",
           "| mix | core 0 | core 1 | core 2 | core 3 | clears |",
           "|---|---|---|---|---|---|", *bl_rows, ""]
    path = C.ROOT / "docs/tables/stepb_bliss.md"
    path.write_text("\n".join(out))
    print("\n".join(out))


if __name__ == "__main__":
    main()
