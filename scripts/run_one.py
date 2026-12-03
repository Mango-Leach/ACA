#!/usr/bin/env python3
"""Run ONE Ramulator simulation and write a JSON with all stats plus derived metrics.

Examples:
  python3 scripts/run_one.py --policy frfcfs --mix all_stream --insts 2000000 --out results/x.json
  python3 scripts/run_one.py --policy frfcfs --traces stream_c0 --insts 2000000 --out results/alone.json
  python3 scripts/run_one.py --policy frfcfs --mix balanced --set wr_high_watermark=0.9 ...

The JSON contains: meta (command, versions, traces with sha256, params), stats (the full
nested sim.stats dict), and derived (per-core IPC, row-hit rate, ...).  One process per
simulation, so a crash or leak never contaminates another run.
"""

import argparse
import json
import os
import platform
import subprocess
import sys
import time

import common as C

sys.path.insert(0, str(C.RAMULATOR / "python"))
import ramulator as R  # noqa: E402

import policies  # noqa: E402


def git_rev(path):
    try:
        rev = subprocess.check_output(["git", "-C", str(path), "rev-parse", "HEAD"], text=True).strip()
        # untracked files (e.g. results being written by a batch) do not make the code dirty
        dirty = subprocess.check_output(["git", "-C", str(path), "status", "--porcelain",
                                         "--untracked-files=no"], text=True)
        return rev + ("-dirty" if dirty.strip() else "")
    except Exception:
        return "unknown"


def parse_set(items):
    out = {}
    for it in items or []:
        k, v = it.split("=", 1)
        v = {"True": "true", "False": "false"}.get(v, v)   # accept Python spelling too
        try:
            v = json.loads(v)          # numbers, bools, lists
        except json.JSONDecodeError:
            pass                       # leave as string
        out[k] = v
    return out


def build_sim(trace_files, insts, policy, params, frontend_cfg):
    frontend = R.frontend.SimpleO3(
        **frontend_cfg,
        traces=[str(t) for t in trace_files],
        num_expected_insts=insts,
        translation=R.translation.NoTranslation(max_addr=C.MAX_ADDR),
    )
    ddr4 = R.dram.DDR4(org_preset="DDR4_8Gb_x8", timing_preset="DDR4_2400R", rank=1)
    sched, refresh, ctrl_kwargs = policies.build(policy, params)
    ctrl = R.controller.GenericDDR(
        dram=ddr4, scheduler=sched, refresh_manager=refresh,
        row_policy=R.row_policy.Open(), addr_mapper=R.addr_mapper.RoBaRaCoCh(),
        **ctrl_kwargs,
    )
    mem = R.memory_system.GenericDRAM(
        clock_ratio=3, controllers=[ctrl],
        channel_mapper=R.channel_mapper.CacheLineInterleave(),
    )
    return R.Simulation(frontend, mem)


def derive(stats, n_cores):
    fe = stats["frontend"]
    ctl = stats["memory_system"]["controller"]
    insts = fe["num_expected_insts"]
    cycles = [fe[f"cycles_recorded_core_{i}"] for i in range(n_cores)]
    accesses = ctl["row_hits"] + ctl["row_misses"] + ctl["row_conflicts"]
    rd = ctl["read_row_hits"] + ctl["read_row_misses"] + ctl["read_row_conflicts"]
    per_core_rd = []
    for i in range(n_cores):
        h = ctl[f"read_row_hits_core_{i}"]
        tot = h + ctl[f"read_row_misses_core_{i}"] + ctl[f"read_row_conflicts_core_{i}"]
        per_core_rd.append({"reads": tot, "row_hit_rate": h / tot if tot else None})
    return {
        "ipc": [insts / c if c else None for c in cycles],
        "cycles_core": cycles,
        "ctrl_cycles": ctl["cycles"],
        "row_hit_rate": ctl["row_hits"] / accesses if accesses else None,
        "read_row_hit_rate": ctl["read_row_hits"] / rd if rd else None,
        "row_conflict_rate": ctl["row_conflicts"] / accesses if accesses else None,
        "avg_read_latency": ctl["avg_read_latency"],
        "reads_served": ctl["num_read_reqs_served"],
        "writes_served": ctl["num_write_reqs_served"],
        "refreshes": ctl["num_maintenance_reqs_served"],
        "total_throughput_MBps": ctl["total_throughput_MBps"],
        "per_core_reads": per_core_rd,
    }


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    g = ap.add_mutually_exclusive_group(required=True)
    g.add_argument("--mix", choices=sorted(C.MIXES))
    g.add_argument("--traces", nargs="+", help="trace ids from the manifest (one per core)")
    ap.add_argument("--policy", required=True)
    ap.add_argument("--insts", type=int, required=True, help="instructions per core")
    ap.add_argument("--set", nargs="*", metavar="KEY=VAL", help="policy/controller parameter overrides")
    ap.add_argument("--seed-set", type=int, default=0, help="trace seed set (0 = primary)")
    ap.add_argument("--out", required=True)
    args = ap.parse_args()

    manifest = json.loads(C.manifest_path(args.seed_set).read_text())
    tids = C.mix_trace_ids(args.mix) if args.mix else args.traces
    for t in tids:
        if t not in manifest["traces"]:
            sys.exit(f"trace {t} not in manifest; run scripts/gen_traces.py --seed-set {args.seed_set}")
    params = parse_set(args.set)
    # frontend overrides use the prefix "fe." (e.g. --set fe.llc_num_mshr_per_core=16)
    frontend_cfg = dict(C.FRONTEND)
    for k in [k for k in params if k.startswith("fe.")]:
        frontend_cfg[k[3:]] = params.pop(k)

    t0 = time.time()
    sim = build_sim([C.trace_path(t, args.seed_set) for t in tids], args.insts, args.policy, params,
                    frontend_cfg)
    sim.run()
    stats = sim.stats
    wall = time.time() - t0

    result = {
        "meta": {
            "command": " ".join([os.path.relpath(sys.argv[0], C.ROOT)] + sys.argv[1:]),
            "mix": args.mix, "policy": args.policy, "params": params, "insts": args.insts,
            "frontend": frontend_cfg, "max_addr": C.MAX_ADDR, "seed_set": args.seed_set,
            "scheduler_params": policies.resolved_params(args.policy, params),
            "traces": [{"id": t, "sha256": manifest["traces"][t]["sha256"],
                        "seed": manifest["traces"][t]["seed"]} for t in tids],
            "aqos_rev": git_rev(C.ROOT), "ramulator_rev": git_rev(C.RAMULATOR),
            "python": platform.python_version(), "host": platform.node(),
            "wall_seconds": round(wall, 3), "finished": time.strftime("%Y-%m-%dT%H:%M:%S"),
        },
        "derived": derive(stats, len(tids)),
        "stats": stats,
    }
    os.makedirs(os.path.dirname(os.path.abspath(args.out)), exist_ok=True)
    tmp = args.out + ".tmp"
    with open(tmp, "w") as f:
        json.dump(result, f, indent=1)
    os.replace(tmp, args.out)     # atomic: a partial file never looks like a finished run
    d = result["derived"]
    print(f"{args.policy} {args.mix or tids}: ipc={[round(x, 3) for x in d['ipc']]} "
          f"ctrl_cycles={d['ctrl_cycles']} rowhit={d['row_hit_rate']:.3f} wall={wall:.1f}s")


if __name__ == "__main__":
    main()
