#!/usr/bin/env python3
"""Generate the synthetic SimpleO3 traces for every (archetype, core slot) used by a mix.

Trace line format (Ramulator SimpleO3, parsed with std::stoll => DECIMAL ONLY):
    <bubble_count> <load_addr> [<store_addr>]
Addresses are cache-line aligned and lie in the core slot's private 512 MiB region.

Writes traces/<id>.trace and traces/manifest.json (parameters, seed, sha256, counts).
Usage: python3 scripts/gen_traces.py [--force]
"""

import argparse
import hashlib
import json
import sys

import numpy as np

import common as C


def gen_addresses(p: dict, rng: np.random.Generator, base: int):
    """Return (load_addrs, bubbles, store_mask) as numpy arrays for one trace."""
    n = p["lines"]
    fp_lines = p["footprint"] // C.LINE
    bubbles = np.full(n, p["bubble"], dtype=np.int64)
    kind = p["kind"]

    if kind == "stream":
        idx = np.arange(n, dtype=np.int64) % fp_lines
    elif kind == "random":
        idx = rng.integers(0, fp_lines, size=n, dtype=np.int64)
    elif kind == "strided":
        stride_lines = p["stride"] // C.LINE           # 128 lines = one row
        n_strides = fp_lines // stride_lines           # rows*banks covered by the footprint
        i = np.arange(n, dtype=np.int64)
        k = i % n_strides                              # which stride step (row/bank)
        off = (i // n_strides) % stride_lines          # which line inside the row
        idx = k * stride_lines + off
    elif kind == "phased":
        seg = p["segment"]
        i = np.arange(n, dtype=np.int64)
        is_random = (i // seg) % 2 == 1
        idx = i % fp_lines                             # stream part
        rnd = rng.integers(0, C.REGION_BYTES // C.LINE, size=n, dtype=np.int64)
        idx = np.where(is_random, rnd, idx)
        bubbles = np.where(is_random, p["random_bubble"], p["bubble"]).astype(np.int64)
    else:
        raise ValueError(kind)

    addrs = base + idx * C.LINE
    store_mask = np.zeros(n, dtype=bool)
    if p.get("store_prob", 0) > 0:
        store_mask = rng.random(n) < p["store_prob"]
    return addrs, bubbles, store_mask


def write_trace(tid, arch, slot, seed_set):
    p = C.ARCHETYPES[arch]
    seed = C.trace_seed(arch, slot, seed_set)
    rng = np.random.default_rng(seed)
    base = slot * C.REGION_BYTES
    addrs, bubbles, store_mask = gen_addresses(p, rng, base)

    assert addrs.min() >= base and addrs.max() < base + C.REGION_BYTES
    assert (addrs % C.LINE == 0).all() and addrs.max() < C.MAX_ADDR

    lines = []
    for b, a, s in zip(bubbles.tolist(), addrs.tolist(), store_mask.tolist()):
        # read-modify-write: the store goes to the same line as the load
        lines.append(f"{b} {a} {a}" if s else f"{b} {a}")
    text = "\n".join(lines) + "\n"
    path = C.trace_path(tid, seed_set)
    path.write_text(text)

    return {
        "id": tid, "archetype": arch, "slot": slot, "seed": seed, "params": p,
        "region_base": base, "file": path.name,
        "sha256": hashlib.sha256(text.encode()).hexdigest(),
        "num_lines": len(lines),
        "num_stores": int(store_mask.sum()),
        "distinct_lines": int(np.unique(addrs).size),
        "insts_per_pass": int((bubbles + 1).sum()),
    }


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--force", action="store_true", help="regenerate even if manifest matches")
    ap.add_argument("--seed-set", type=int, default=0, help="0 = primary traces; k>=1 -> traces/seed<k>/")
    args = ap.parse_args()
    ss = args.seed_set
    C.trace_dir(ss).mkdir(parents=True, exist_ok=True)
    mpath = C.manifest_path(ss)

    old = json.loads(mpath.read_text()) if mpath.exists() else {"traces": {}}
    entries = {}
    for tid in C.all_trace_ids():
        arch, slot = tid.rsplit("_c", 1)
        slot = int(slot)
        prev = old["traces"].get(tid)
        if (not args.force and prev and prev["params"] == C.ARCHETYPES[arch]
                and prev["seed"] == C.trace_seed(arch, slot, ss) and C.trace_path(tid, ss).exists()):
            entries[tid] = prev
            print(f"keep  {tid}")
            continue
        entries[tid] = write_trace(tid, arch, slot, ss)
        print(f"wrote {tid}: {entries[tid]['num_lines']} lines, "
              f"{entries[tid]['distinct_lines']} distinct, sha {entries[tid]['sha256'][:12]}")

    manifest = {
        "generator": "scripts/gen_traces.py", "numpy": np.__version__, "python": sys.version.split()[0],
        "base_seed": C.BASE_SEED, "seed_set": ss, "region_bytes": C.REGION_BYTES,
        "max_addr": C.MAX_ADDR, "mixes": C.MIXES, "traces": entries,
    }
    mpath.write_text(json.dumps(manifest, indent=1))
    print(f"manifest: {len(entries)} traces")


if __name__ == "__main__":
    main()
