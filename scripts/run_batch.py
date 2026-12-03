#!/usr/bin/env python3
"""Run a named experiment's job list in parallel, one subprocess per simulation.

Caching: a job whose output JSON already exists is skipped (delete the file to rerun).
Each job's stdout/stderr goes to results/<exp>/logs/<name>.log.

Usage: python3 scripts/run_batch.py <experiment> [-j N] [--dry-run]
Experiments are defined in scripts/experiments.py.
"""

import argparse
import concurrent.futures as cf
import json
import os
import subprocess
import sys
import time

import common as C
import experiments


def run_job(job):
    out = C.ROOT / job["out"]
    if out.exists():
        return job, "cached", 0.0
    log = out.parent / "logs" / (out.stem + ".log")
    log.parent.mkdir(parents=True, exist_ok=True)
    cmd = [sys.executable, str(C.ROOT / "scripts" / "run_one.py"), "--policy", job["policy"],
           "--insts", str(job["insts"]), "--out", str(out)]
    cmd += ["--mix", job["mix"]] if job.get("mix") else ["--traces", *job["traces"]]
    if job.get("seed_set"):
        cmd += ["--seed-set", str(job["seed_set"])]
    if job.get("set"):
        # JSON-encode values so bools arrive as true/false (Python's str(True) is not JSON)
        cmd += ["--set", *[f"{k}={json.dumps(v)}" for k, v in job["set"].items()]]
    t0 = time.time()
    with open(log, "w") as f:
        f.write(" ".join(cmd) + "\n")
        f.flush()
        rc = subprocess.call(cmd, stdout=f, stderr=subprocess.STDOUT, cwd=C.ROOT)
    return job, ("ok" if rc == 0 else f"FAILED rc={rc} (see {log})"), time.time() - t0


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("experiment", choices=sorted(experiments.EXPERIMENTS))
    ap.add_argument("-j", "--jobs", type=int, default=max(1, (os.cpu_count() or 2) // 2))
    ap.add_argument("--dry-run", action="store_true")
    args = ap.parse_args()

    jobs = experiments.EXPERIMENTS[args.experiment]()
    print(f"{args.experiment}: {len(jobs)} jobs, {args.jobs} parallel")
    if args.dry_run:
        for j in jobs:
            print(" ", j)
        return
    t0, failed = time.time(), 0
    with cf.ThreadPoolExecutor(args.jobs) as ex:
        for job, status, dt in ex.map(run_job, jobs):
            failed += status.startswith("FAILED")
            print(f"  [{status:>6}] {dt:6.1f}s  {job['out']}", flush=True)
    print(f"done in {time.time() - t0:.0f}s, {failed} failed")
    sys.exit(1 if failed else 0)


if __name__ == "__main__":
    main()
