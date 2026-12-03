#!/usr/bin/env python3
"""Phase 3 equivalence report.  Exits non-zero if an exact-equivalence check fails.

Exact checks (all controller + frontend stats must be identical, the scheduler's own
counters excluded):
  (a) patched-build frfcfs        == unpatched baseline frfcfs        (patch is neutral)
  (b) patched-build frfcfs_rowhit == unpatched baseline frfcfs_rowhit
  (c) aqos_eq        == frfcfs          (w_age only)
  (d) aqos_eq_rowhit == frfcfs_rowhit   (w_age only + protect_rowhit)
Side by side (not expected identical): aqos_rowfirst (spec sanity config: huge w_rowhit +
age, no override) and aqos (spec defaults).
Writes docs/tables/phase3_equivalence.md.
"""

import sys

import common as C
import metrics as M


def core_stats(run):
    s = run["stats"]
    ctl = {k: v for k, v in s["memory_system"]["controller"].items() if k != "scheduler"}
    return {"frontend": s["frontend"], "controller": ctl}


def diff_keys(a, b):
    ca, cb = core_stats(a), core_stats(b)
    out = []
    for part in ca:
        for k in sorted(set(ca[part]) | set(cb[part])):
            if ca[part].get(k) != cb[part].get(k):
                out.append(f"{part}.{k}")
    return out


def main():
    lines, fails = [f"# Phase 3 equivalence (N = {C.INSTS:,} insts/core)\n"], []
    lines.append("## Exact checks (identical frontend + controller stats)\n")
    lines.append("| mix | (a) patch neutral FRFCFS | (b) patch neutral RowHit | (c) aqos_eq = FRFCFS | "
                 "(d) aqos_eq_rowhit = RowHit |")
    lines.append("|---|---|---|---|---|")
    pairs = [("results/baseline/{m}__frfcfs.json", "results/phase3/{m}__frfcfs.json"),
             ("results/baseline/{m}__frfcfs_rowhit.json", "results/phase3/{m}__frfcfs_rowhit.json"),
             ("results/phase3/{m}__frfcfs.json", "results/phase3/{m}__aqos_eq.json"),
             ("results/phase3/{m}__frfcfs_rowhit.json", "results/phase3/{m}__aqos_eq_rowhit.json")]
    for mix in C.MIXES_4:
        cells = []
        for pa, pb in pairs:
            d = diff_keys(M.load(pa.format(m=mix)), M.load(pb.format(m=mix)))
            cells.append("identical" if not d else f"**DIFF** ({len(d)} stats, e.g. {d[0]})")
            if d:
                fails.append(f"{mix}: {pa} vs {pb}: {d[:5]}")
        lines.append(f"| {mix} | " + " | ".join(cells) + " |")

    lines.append("\n## Side by side\n")
    lines.append("WS = weighted speedup, MS = max slowdown, hit = row-hit rate, lat = avg read latency "
                 "(controller cycles), maxwait = longest request wait (scheduler counter).\n")
    pols = ["frfcfs", "aqos_eq", "frfcfs_rowhit", "aqos_eq_rowhit", "aqos_rowfirst", "aqos"]
    lines.append("| mix | " + " | ".join(pols) + " |")
    lines.append("|---|" + "---|" * len(pols))
    for mix in C.MIXES_4:
        cells = []
        for p in pols:
            run = M.load(f"results/phase3/{mix}__{p}.json")
            m = M.mix_metrics(run)
            sch = run["stats"]["memory_system"]["controller"].get("scheduler", {})
            mw = f" / mw {sch['max_wait_cycles']}" if "max_wait_cycles" in sch else ""
            cells.append(f"WS {m['ws']:.3f} / MS {m['ms']:.2f} / hit {m['row_hit_rate']:.3f} / "
                         f"lat {m['avg_read_latency']:.0f}{mw}")
        lines.append(f"| {mix} | " + " | ".join(cells) + " |")

    lines.append("\n## Starvation bound (aqos defaults, age_threshold = 4000)\n")
    lines.append("Waits are arrive -> final command, in controller cycles. Writes are posted (cores do "
                 "not stall on them) and are only scheduled in write mode, so their waits are bounded "
                 "by the watermark policy, not by the override.\n")
    lines.append("| mix | overrides | read max wait | reads over thr | write max wait | writes over thr |")
    lines.append("|---|---|---|---|---|---|")
    for mix in C.MIXES_4:
        sch = M.load(f"results/phase3/{mix}__aqos.json")["stats"]["memory_system"]["controller"]["scheduler"]
        lines.append(f"| {mix} | {sch['starvation_overrides']} | {sch['max_wait_cycles_read']} | "
                     f"{sch['reads_over_age_threshold']} | {sch['max_wait_cycles_write']} | "
                     f"{sch['writes_over_age_threshold']} |")
        if sch["reads_over_age_threshold"]:
            fails.append(f"{mix}: {sch['reads_over_age_threshold']} reads waited beyond age_threshold")

    lines.append("\n**Exact-check failures:** " + ("; ".join(fails) if fails else "none"))
    path = C.ROOT / "docs" / "tables" / "phase3_equivalence.md"
    path.write_text("\n".join(lines) + "\n")
    print("\n".join(lines))
    sys.exit(1 if fails else 0)


if __name__ == "__main__":
    main()
