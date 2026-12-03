"""Job lists for scripts/run_batch.py.  A job = dict(policy, insts, mix | traces, set, seed_set, out).

Output layout:
  results/alone[/seed<k>]/<trace>__frfcfs__<insts>.json     IPC_alone (stock FR-FCFS, one core)
  results/<experiment>/[seed<k>/]<mix>__<policy>[__<arm>].json
"""

import common as C

SEED_SETS = (0, 1, 2)


def _seed_dir(seed_set):
    return "" if seed_set == 0 else f"seed{seed_set}/"


def alone_out(tid, insts=C.INSTS, seed_set=0):
    return f"results/alone/{_seed_dir(seed_set)}{tid}__frfcfs__{insts}.json"


def alone_jobs(seed_set=0):
    return [dict(policy="frfcfs", insts=C.INSTS, traces=[t], seed_set=seed_set,
                 out=alone_out(t, C.INSTS, seed_set)) for t in C.all_trace_ids()]


def phase1():
    jobs = alone_jobs()
    for mix in C.MIXES_4:
        for pol in ("frfcfs", "frfcfs_rowhit"):
            jobs.append(dict(policy=pol, insts=C.INSTS, mix=mix,
                             out=f"results/baseline/{mix}__{pol}.json"))
    return jobs


PHASE3_POLICIES = ("frfcfs", "frfcfs_rowhit", "aqos_eq", "aqos_eq_rowhit", "aqos_rowfirst", "aqos")


def phase3():
    """Equivalence: stock schedulers rerun on the patched build + AdaptiveQoS presets."""
    return [dict(policy=pol, insts=C.INSTS, mix=mix, out=f"results/phase3/{mix}__{pol}.json")
            for mix in C.MIXES_4 for pol in PHASE3_POLICIES]


# ---- Phase 2 / E1: static arms -------------------------------------------------------
# Spec grid: age threshold x write-watermark pair = 9 arms; we add protect_rowhit {0,1}
# (Phase 3 showed the RowHit rule matters) -> 18 static arms, all with spec default weights.
AGE_ARMS = (1000, 4000, 16000)
WM_ARMS = ((0.2, 0.5), (0.4, 0.8), (0.6, 0.9))
PROTECT_ARMS = (False, True)


def arm_name(age, wm, protect):
    return f"t{age}_w{wm[0]}-{wm[1]}_p{int(protect)}"


ARMS = {arm_name(a, w, p): dict(age_threshold=a, wr_low_watermark=w[0], wr_high_watermark=w[1],
                                protect_rowhit=p)
        for p in PROTECT_ARMS for a in AGE_ARMS for w in WM_ARMS}
DEFAULT_ARM = arm_name(4000, (0.4, 0.8), False)   # the spec's starting (middle) arm


# ---- E1 v2 grid (after Gate 2): the age threshold had no effect (reads never wait > 2.4k
# cycles), so it is fixed at the spec default 4000 and replaced by the knobs that mattered.
# The v2 default arm is the same configuration as the v1 default arm.
V2_ROWHIT = (0.0, 4.0)
V2_BPAR = (0.0, 0.5)


def arm_name_v2(rowhit, bpar, protect, wm):
    return f"r{rowhit:g}_b{bpar:g}_p{int(protect)}_w{wm[0]}-{wm[1]}"


ARMS_V2 = {arm_name_v2(r, b, p, w): dict(w_rowhit=r, w_bpar=b, protect_rowhit=p,
                                         wr_low_watermark=w[0], wr_high_watermark=w[1])
           for r in V2_ROWHIT for b in V2_BPAR for p in PROTECT_ARMS for w in WM_ARMS}
DEFAULT_ARM_V2 = arm_name_v2(4.0, 0.5, False, (0.4, 0.8))

GRIDS = {
    "v1": dict(arms=ARMS, default=DEFAULT_ARM, dir="e1",
               desc=f"age_threshold {AGE_ARMS} x watermarks {WM_ARMS} x protect_rowhit {{0,1}}"),
    "v2": dict(arms=ARMS_V2, default=DEFAULT_ARM_V2, dir="e1v2",
               desc=f"w_rowhit {V2_ROWHIT} x w_bpar {V2_BPAR} x protect_rowhit {{0,1}} x watermarks "
                    f"{WM_ARMS}; age_threshold 4000"),
}


def arm_out(mix, arm, seed_set=0, grid="v1"):
    return f"results/{GRIDS[grid]['dir']}/{_seed_dir(seed_set)}{mix}__aqos__{arm}.json"


def e1v2():
    return [dict(policy="aqos", insts=C.INSTS, mix=mix, seed_set=ss, set=ARMS_V2[arm],
                 out=arm_out(mix, arm, ss, "v2"))
            for ss in SEED_SETS for mix in C.MIXES_4 for arm in ARMS_V2]


def base_out(mix, pol, seed_set=0):
    """Stock baselines per seed set (seed 0 reuses the Phase 1 baseline runs)."""
    if seed_set == 0:
        return f"results/baseline/{mix}__{pol}.json"
    return f"results/baseline/{_seed_dir(seed_set)}{mix}__{pol}.json"


def phase2():
    jobs = []
    for ss in SEED_SETS:
        if ss:
            jobs += alone_jobs(ss)
            jobs += [dict(policy=pol, insts=C.INSTS, mix=mix, seed_set=ss, out=base_out(mix, pol, ss))
                     for mix in C.MIXES_4 for pol in ("frfcfs", "frfcfs_rowhit")]
        jobs += [dict(policy="aqos", insts=C.INSTS, mix=mix, seed_set=ss, set=ARMS[arm],
                      out=arm_out(mix, arm, ss))
                 for mix in C.MIXES_4 for arm in ARMS]
    return jobs


# ---- Course-project main comparison (scope change 2026-12-03) ----------------------------
# FR-FCFS results are the baseline runs (results/baseline[/seed<k>]); new policies go to
# results/main[/seed<k>]/<mix>__<policy>.json
def main_out(mix, policy, seed_set=0):
    if policy == "frfcfs":
        return base_out(mix, "frfcfs", seed_set)
    return f"results/main/{_seed_dir(seed_set)}{mix}__{policy}.json"


def stepb():
    return [dict(policy="bliss", insts=C.INSTS, mix=mix, seed_set=ss, out=main_out(mix, "bliss", ss))
            for ss in SEED_SETS for mix in C.MIXES_4]


def stepc():
    """AdaptiveQoS scoring only and + slowdown term, 8 mixes x 3 seed sets."""
    return [dict(policy=p, insts=C.INSTS, mix=mix, seed_set=ss, out=main_out(mix, p, ss))
            for ss in SEED_SETS for mix in C.MIXES_4 for p in ("aqos", "aqos_slow")]


def stepd():
    """Ablation added in Step D: priority windows on, slowdown term off."""
    return [dict(policy="aqos_win", insts=C.INSTS, mix=mix, seed_set=ss, out=main_out(mix, "aqos_win", ss))
            for ss in SEED_SETS for mix in C.MIXES_4]


def regress():
    """Re-runs used to check that a code change altered nothing it should not have."""
    return [dict(policy=p, insts=C.INSTS, mix=mix, out=f"results/regress/{mix}__{p}.json")
            for mix in C.MIXES_4 for p in ("aqos_eq", "aqos_eq_rowhit", "aqos", "aqos_slow")]


def course():
    """Everything the course-project results (Steps B-D) need, all 3 seed sets:
    IPC_alone runs, FR-FCFS baselines, BLISS, AQoS scoring only, + windows only, + slowdown."""
    jobs = []
    for ss in SEED_SETS:
        jobs += alone_jobs(ss)
        jobs += [dict(policy="frfcfs", insts=C.INSTS, mix=mix, seed_set=ss, out=base_out(mix, "frfcfs", ss))
                 for mix in C.MIXES_4]
    return jobs + stepb() + stepc() + stepd()


EXPERIMENTS = {
    "course": course,
    "stepb": stepb,
    "stepc": stepc,
    "stepd": stepd,
    "regress": regress,
    "alone": alone_jobs,
    "phase1": phase1,
    "phase3": phase3,
    "phase2": phase2,
    "e1v2": e1v2,
}
