"""Shared constants and definitions for the AQoS experiment scripts.

Everything that defines *what* is simulated (address layout, archetypes, mixes, run length)
lives here so that every script agrees on it and so it is recorded once.
"""

from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]          # ~/aqos
RAMULATOR = ROOT / "ramulator2"
TRACES = ROOT / "traces"
RESULTS = ROOT / "results"
FIGURES = ROOT / "figures"
MANIFEST = TRACES / "manifest.json"

# ---------------------------------------------------------------------------
# Address layout (DDR4_8Gb_x8, 1 channel, 1 rank, RoBaRaCoCh; checked in source):
#   bits [5:0] byte-in-line, [12:6] column (128 lines = 8 KiB row),
#   [14:13] bank group, [16:15] bank, [32:17] row.  Device capacity = 8 GiB.
# Each core slot owns a private 512 MiB region = 4096 rows in every bank, so
# cores never share rows but do share all 16 banks (the source of interference).
# ---------------------------------------------------------------------------
LINE = 64
ROW_BYTES = 8 * 1024                 # one DRAM row (per bank) in this layout
REGION_BYTES = 512 * 1024 * 1024
MAX_ADDR = 8 * 1024 * 1024 * 1024    # NoTranslation wraps modulo this; = device size
BASE_SEED = 20261202

# SimpleO3 frontend settings.  LLC MSHRs: the stock 16/core makes a shared pool that
# the cores fill in fixed tick order (core 0 first), which starves the highest-numbered
# core in memory-intensive mixes -- a frontend artifact, not DRAM interference.  With
# 32/core the pool (32*N) exceeds the worst-case outstanding loads (window 128 / 5 insts
# per access ~= 26 per core), so contention moves to the memory controller queues.
FRONTEND = dict(clock_ratio=8, llc_num_mshr_per_core=32)

# ---------------------------------------------------------------------------
# Workload archetypes.  bubble = non-memory instructions before each access, so
# one trace line retires (bubble + 1) instructions (the store, if any, does not
# occupy the instruction window in SimpleO3).
# Footprints are >= 64 MiB per core, far above the 2 MiB/core shared LLC.
# ---------------------------------------------------------------------------
ARCHETYPES = {
    # sequential lines over 64 MiB, little compute: memory hog with high row locality
    "stream":  dict(kind="stream",  lines=1_000_000, footprint=64 << 20, bubble=4),
    # uniform random lines over the whole 512 MiB region: low row locality
    "random":  dict(kind="random",  lines=1_000_000, footprint=REGION_BYTES, bubble=10),
    # random, long compute gaps: latency-sensitive, low intensity
    "light":   dict(kind="random",  lines=200_000,   footprint=REGION_BYTES, bubble=200),
    # stream where ~50% of accesses also store to the same line (read-modify-write):
    # the dirty lines are later evicted as DRAM writes
    "rwmix":   dict(kind="stream",  lines=1_000_000, footprint=64 << 20, bubble=6, store_prob=0.5),
    # stride of one row (8 KiB) -> consecutive accesses hit different banks/rows;
    # the inner offset advances once per pass so every line in 64 MiB is touched
    "strided": dict(kind="strided", lines=1_000_000, footprint=64 << 20, bubble=6, stride=ROW_BYTES),
    # alternating segments: stream (bubble 4) / random (bubble 10)
    "phased":  dict(kind="phased",  lines=1_000_000, footprint=64 << 20, bubble=4,
                    random_bubble=10, segment=20_000),
}

# Run length: instructions per core.  Every core must retire INSTS; IPC_i is measured at
# the cycle core i reaches it (cores keep running, so interference continues to the end).
# 1M insts ~= 4.6M controller cycles for all_stream (~90 epochs of 50k, ~490 nREFI).
INSTS = 1_000_000
ARCH_INDEX = {name: i for i, name in enumerate(ARCHETYPES)}

MIXES_4 = {
    "hog_vs_victims": ["stream", "random", "random", "light"],
    "all_stream":     ["stream", "stream", "stream", "stream"],
    "all_random":     ["random", "random", "random", "random"],
    "write_heavy":    ["rwmix", "rwmix", "random", "light"],
    "balanced":       ["stream", "random", "strided", "light"],
    "phase_change":   ["phased", "random", "phased", "light"],
    "two_hogs":       ["stream", "rwmix", "random", "random"],
    "light_mix":      ["light", "light", "random", "strided"],
}
MIXES = dict(MIXES_4)


def trace_id(arch: str, slot: int) -> str:
    """One trace per (archetype, core slot); reused by every mix and by IPC_alone."""
    return f"{arch}_c{slot}"


# Seed sets: set 0 is the primary trace set (traces/*.trace).  Sets k >= 1 regenerate every
# trace with BASE_SEED + k (traces/seed<k>/) to measure how much results depend on the random
# draw.  stream/strided traces have no randomness, so they are identical in every set.
def trace_seed(arch: str, slot: int, seed_set: int = 0) -> int:
    return (BASE_SEED + seed_set) * 1000 + ARCH_INDEX[arch] * 16 + slot


def trace_dir(seed_set: int = 0) -> Path:
    return TRACES if seed_set == 0 else TRACES / f"seed{seed_set}"


def manifest_path(seed_set: int = 0) -> Path:
    return trace_dir(seed_set) / "manifest.json"


def trace_path(tid: str, seed_set: int = 0) -> Path:
    return trace_dir(seed_set) / f"{tid}.trace"


def mix_trace_ids(mix: str):
    return [trace_id(a, s) for s, a in enumerate(MIXES[mix])]


def all_trace_ids():
    ids = []
    for mix in MIXES:
        for tid in mix_trace_ids(mix):
            if tid not in ids:
                ids.append(tid)
    return ids
