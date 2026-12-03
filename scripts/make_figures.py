"""Regenerate every table and figure from the raw result JSONs in results/.

    python3 scripts/make_figures.py            # everything (needs all results, as shipped)
    python3 scripts/make_figures.py --course   # only Steps B-D (needs `run_batch.py course`)

Needs only Python 3 + numpy + matplotlib: it reads results/**/*.json and does NOT need the
simulator, the traces or a network connection.  Outputs: docs/tables/*.md|csv, figures/*.png.
"""

import subprocess
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent

# (script, args, what it writes)
STEPS = [
    ("report_phase1.py", [], "docs/tables/phase1_baseline.md"),
    ("report_phase3.py", [], "docs/tables/phase3_equivalence.md"),
    ("analyze_e1.py", ["--grid", "v1"], "docs/tables/e1_oracle_gap.md, e1_arms.csv, figures/e1_oracle_gap.png"),
    ("report_stepb.py", [], "docs/tables/stepb_bliss.md"),
    ("validate_estimator.py", [], "docs/tables/stepc_estimator.md, figures/stepc_estimator_scatter.png"),
    ("report_main.py", [], "docs/tables/stepd_main.md, figures/stepd_{ws,ms,pareto,ablation}.png"),
]


COURSE = ("report_stepb.py", "validate_estimator.py", "report_main.py")


def main():
    t0 = time.time()
    failed = []
    steps = [s for s in STEPS if "--course" not in sys.argv[1:] or s[0] in COURSE]
    for script, args, outputs in steps:
        r = subprocess.run([sys.executable, str(HERE / script), *args], cwd=HERE.parent,
                           stdout=subprocess.DEVNULL, stderr=subprocess.PIPE, text=True)
        status = "ok" if r.returncode == 0 else f"FAILED (exit {r.returncode})"
        print(f"{script:24s} {status:10s} -> {outputs}")
        if r.returncode:
            failed.append(script)
            print(r.stderr.strip()[-2000:], file=sys.stderr)
    print(f"done in {time.time() - t0:.0f}s, {len(failed)} failed")
    sys.exit(1 if failed else 0)


if __name__ == "__main__":
    main()
