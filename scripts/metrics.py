"""Multi-core metrics computed from run_one JSON files.

IPC_alone_i comes from running trace i alone under stock FR-FCFS (results/alone/),
and is reused for every policy:
  weighted speedup  WS = sum_i IPC_shared_i / IPC_alone_i
  harmonic speedup  HS = N / sum_i (IPC_alone_i / IPC_shared_i)
  maximum slowdown  MS = max_i IPC_alone_i / IPC_shared_i
"""

import json

import common as C
import experiments

NREFI = 9363  # DDR4_2400R, controller cycles (printed by the DDR4 verbose dump)


def load(path):
    with open(C.ROOT / path) as f:
        return json.load(f)


def ipc_alone(tid, insts=C.INSTS, seed_set=0):
    return load(experiments.alone_out(tid, insts, seed_set))["derived"]["ipc"][0]


def mix_metrics(run):
    tids = [t["id"] for t in run["meta"]["traces"]]
    shared = run["derived"]["ipc"]
    ss = run["meta"].get("seed_set", 0)
    alone = [ipc_alone(t, run["meta"]["insts"], ss) for t in tids]
    slow = [a / s for a, s in zip(alone, shared)]
    d = run["derived"]
    return {
        "traces": tids, "ipc_shared": shared, "ipc_alone": alone, "slowdowns": slow,
        "ws": sum(s / a for s, a in zip(shared, alone)),
        "hs": len(tids) / sum(slow),
        "ms": max(slow),
        "row_hit_rate": d["row_hit_rate"], "avg_read_latency": d["avg_read_latency"],
        "ctrl_cycles": d["ctrl_cycles"], "refreshes": d["refreshes"],
        "bw_MBps": d["total_throughput_MBps"], "reads": d["reads_served"], "writes": d["writes_served"],
    }
