# Evaluation protocol and refocused plan (decided at Gate 2, option A + B)

> **SUPERSEDED on 2026-12-03** by the course-project scope change (see
> `docs/oracle_gap_summary.md` and the README). Kept for the record. Still valid: tuning
> choices are made on seed set 0 only, and FRFCFS-RowHit is worth reporting as a reference.
> Dropped: online tuners, the v2 grid, p99/refresh-aware work, 8-core hold-out mixes.

## Why the plan changed
E1 with the spec grid (age threshold x watermarks x protect_rowhit) showed:
- a real gain over the spec default arm (+3.6% WS, -7.5% max slowdown on average, far above
  seed noise), but mostly from the row-hit protection rule, which stock FRFCFS-RowHit already has;
- the age threshold has no effect (reads never wait more than 2.4k cycles);
- one good static arm captures nearly everything (oracle minus best global arm is about 0.2 WS
  points outside all_stream).

So the project is refocused:
- **A.** Tune the knobs that actually change per mix (`w_rowhit`, `w_bpar`, `protect_rowhit`,
  watermarks). This is E1 grid v2, and those are the arms the Phase 4 tuners choose among.
- **B.** The headline becomes **fairness and tail latency** (RQ3, RQ4). The online learner is
  evaluated as a *robustness* mechanism: does it match the best static arm without the
  per-mix losses a fixed choice can suffer (all_stream: -11% WS)?

## Baselines always reported
FRFCFS (B0, stock), **FRFCFS-RowHit (B0', stock, the strongest simple policy here)**,
best static arm (B1), PAR-BS, BLISS.

## Primary metrics (in this order)
1. maximum slowdown (fairness)
2. p99 / p95 read latency (Phase 7 histogram)
3. harmonic speedup (balances throughput and fairness)
4. weighted speedup (throughput; must not regress materially)
Each one is reported per mix and as a geometric mean over mixes, always next to FRFCFS-RowHit.

## Tuning vs reporting (rule 5)
- **Tuning data:** seed set 0 of the eight 4-core mixes. Every parameter we choose (default
  weights, tuner hyper-parameters, fair_lambda, estimator window, refresh thresholds) is chosen
  only by looking at seed 0.
- **Reporting data:** seed sets 1 and 2 of the same mixes, plus the 8-core mixes (added in
  Phase 8), which are never used for any choice.
- "Best static arm" (B1) is reported two ways: per-mix oracle (in-sample, an upper bound,
  labelled as such) and leave-one-mix-out (an honest static choice).
- Limitation stated in the report: seeds 1-2 differ from seed 0 only in the random draws of
  the random archetypes (stream/strided traces are identical), so the seed hold-out is weaker
  than a new-workload hold-out. The 8-core mixes are the stronger hold-out.

## Consequences for later phases
- Phase 4 tuners: arms = E1 v2 grid (or its non-dominated subset). Reward uses fair_lambda > 0,
  so max slowdown matters to the learner.
- Phase 5 slowdown estimator: central to RQ3. Its accuracy (E4) is reported in full, including if it is poor.
- Phase 7 refresh-aware + histogram: p99 is a headline metric, so the histogram comes first.
