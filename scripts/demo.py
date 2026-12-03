"""Demo: one 4-core mix under FR-FCFS and under AdaptiveQoS + slowdown, side by side.

    python3 scripts/demo.py                      # default mix: write_heavy
    python3 scripts/demo.py --mix hog_vs_victims # any of the 8 mixes

Works offline once the simulator is built (bash scripts/setup_sim.sh).  Traces are generated
(deterministically, from fixed seeds) if they are missing.  The two simulations run in parallel;
on our machine the whole demo takes well under a minute.  Outputs go to logs/demo/ (not tracked).

Note: write_heavy is the default because it shows the clearest fairness effect. It is the BEST
case for AdaptiveQoS + slowdown, not a typical one; docs/results.md lists the mixes where it loses
(e.g. hog_vs_victims, all_stream, all_random).
"""

import argparse
import subprocess
import sys
import time

import common as C
import experiments as E
import metrics as M

POLICIES = (("frfcfs", "FR-FCFS"), ("aqos_slow", "AQoS + slowdown"))


def run(cmd):
    return subprocess.Popen([sys.executable, *cmd], cwd=C.ROOT, stdout=subprocess.PIPE,
                            stderr=subprocess.STDOUT, text=True)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--mix", default="write_heavy", choices=sorted(C.MIXES_4))
    ap.add_argument("--insts", type=int, default=C.INSTS)
    a = ap.parse_args()
    t0 = time.time()
    traces = C.MIXES_4[a.mix]
    tids = [C.trace_id(arch, slot) for slot, arch in enumerate(traces)]

    # 1. traces (seed set 0)
    if not all(C.trace_path(t).exists() for t in tids):
        print("generating traces (seed set 0) ...")
        subprocess.run([sys.executable, "scripts/gen_traces.py"], cwd=C.ROOT, check=True)

    # 2. IPC_alone: the recorded single-core runs (results/alone/, part of the repo)
    for t in tids:
        if a.insts != C.INSTS or not (C.ROOT / E.alone_out(t)).exists():
            raise SystemExit(f"missing {E.alone_out(t)}: run `python3 scripts/run_batch.py alone` first "
                             "(or use the default --insts)")

    # 3. the two 4-core runs, in parallel
    outdir = C.ROOT / "logs/demo"
    outdir.mkdir(parents=True, exist_ok=True)
    procs = []
    for pol, _ in POLICIES:
        out = outdir / f"{a.mix}__{pol}.json"
        print(f"running {a.mix} under {pol} ({a.insts:,} instructions/core) ...")
        procs.append((pol, run(["scripts/run_one.py", "--policy", pol, "--mix", a.mix,
                                "--insts", str(a.insts), "--out", str(out)])))
    for pol, p in procs:
        log = p.communicate()[0]
        if p.returncode:
            print(log)
            raise SystemExit(f"simulation {pol} failed")

    # 4. side-by-side report
    res = {pol: M.mix_metrics(M.load(outdir / f"{a.mix}__{pol}.json")) for pol, _ in POLICIES}
    w = 18
    print(f"\nmix {a.mix}: cores = {', '.join(traces)}")
    print(f"{'':28s}" + "".join(f"{lab:>{w}s}" for _, lab in POLICIES))
    for k, t in enumerate(tids):
        print(f"slowdown core {k} ({traces[k]:7s})    " +
              "".join(f"{res[p]['slowdowns'][k]:>{w}.2f}" for p, _ in POLICIES))
    rows = [("weighted speedup (higher=better)", "ws", ".3f"), ("max slowdown (lower=better)", "ms", ".2f"),
            ("harmonic speedup (higher=better)", "hs", ".3f"), ("row-buffer hit rate", "row_hit_rate", ".3f"),
            ("avg read latency (cycles)", "avg_read_latency", ".1f")]
    for lab, key, f in rows:
        print(f"{lab:34s}" + "".join(f"{res[p][key]:>{w - 6}{f}}      " for p, _ in POLICIES))
    f, s = res["frfcfs"], res["aqos_slow"]
    print(f"\nAQoS + slowdown vs FR-FCFS: WS {100 * (s['ws'] / f['ws'] - 1):+.1f}%, "
          f"max slowdown {100 * (s['ms'] / f['ms'] - 1):+.1f}%")
    print(f"(results: {outdir.relative_to(C.ROOT)}/ ; total demo time {time.time() - t0:.0f}s)")


if __name__ == "__main__":
    main()
