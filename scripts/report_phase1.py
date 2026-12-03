#!/usr/bin/env python3
"""Phase 1 report: IPC_alone table, FR-FCFS baseline per mix, and Gate 1 sanity checks.
Writes docs/tables/phase1_baseline.md and exits non-zero if a check fails."""

import sys

import common as C
import metrics as M
from experiments import alone_out


def main():
    out, fails = [], []
    out.append(f"# Phase 1 baseline (N = {C.INSTS:,} insts/core, DDR4-2400, 1 ch / 1 rank)\n")

    out.append("## IPC_alone (stock FR-FCFS, single core)\n")
    out.append("| trace | IPC_alone | row-hit rate | avg read lat (cyc) | reads | writes |")
    out.append("|---|---|---|---|---|---|")
    for t in C.all_trace_ids():
        r = M.load(alone_out(t))["derived"]
        out.append(f"| {t} | {r['ipc'][0]:.4f} | {r['row_hit_rate']:.3f} | {r['avg_read_latency']:.1f} "
                   f"| {r['reads_served']} | {r['writes_served']} |")

    for pol in ("frfcfs", "frfcfs_rowhit"):
        out.append(f"\n## 4-core mixes under `{pol}`\n")
        out.append("| mix | WS | HS | max slowdown | per-core slowdown | row-hit | avg rd lat | "
                   "BW MB/s | ctrl cycles | refreshes (exp.) |")
        out.append("|---|---|---|---|---|---|---|---|---|---|")
        for mix in C.MIXES_4:
            run = M.load(f"results/baseline/{mix}__{pol}.json")
            m = M.mix_metrics(run)
            exp_ref = m["ctrl_cycles"] // M.NREFI
            out.append(f"| {mix} | {m['ws']:.3f} | {m['hs']:.3f} | {m['ms']:.2f} | "
                       f"{', '.join(f'{s:.2f}' for s in m['slowdowns'])} | {m['row_hit_rate']:.3f} | "
                       f"{m['avg_read_latency']:.1f} | {m['bw_MBps']:.0f} | {m['ctrl_cycles']} | "
                       f"{m['refreshes']} ({exp_ref}) |")
            if any(x is None or x <= 0 for x in m["ipc_shared"]):
                fails.append(f"{mix}/{pol}: a core did not finish")
            if abs(m["refreshes"] - exp_ref) > 1:
                fails.append(f"{mix}/{pol}: refreshes {m['refreshes']} != cycles/nREFI {exp_ref}")
            if min(m["slowdowns"]) < 0.95:
                fails.append(f"{mix}/{pol}: a core is >5% FASTER shared than alone ({min(m['slowdowns']):.2f})")

    s = M.load("results/baseline/all_stream__frfcfs.json")["derived"]["row_hit_rate"]
    r = M.load("results/baseline/all_random__frfcfs.json")["derived"]["row_hit_rate"]
    out.append("\n## Gate 1 checks\n")
    out.append(f"- all_stream row-hit rate {s:.3f} (want > 0.8); all_random {r:.3f} (want < 0.1)")
    if not (s > 0.8 and r < 0.1):
        fails.append("row-hit sanity failed")
    out.append(f"- refresh count = floor(ctrl_cycles / nREFI={M.NREFI}) within 1, every run")
    out.append("- every core finished (IPC > 0); no core > 5% faster shared than alone")
    out.append("\n**Failures:** " + ("; ".join(fails) if fails else "none"))

    path = C.ROOT / "docs" / "tables" / "phase1_baseline.md"
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("\n".join(out) + "\n")
    print("\n".join(out))
    sys.exit(1 if fails else 0)


if __name__ == "__main__":
    main()
