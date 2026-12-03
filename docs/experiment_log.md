# Experiment log

## 2026-12-02: Phase 0
- Cloned ramulator2 @ 7bead6cb7c4b (v2.1.0 + later commits).
- Build: Release, Ninja, -j8, 134 targets, **78 s** wall time (WSL2, 16 vCPU). 4 warning lines, all
  from one CMake policy warning (CMakeLists.txt:92, add_custom_target), none from the compiler.
- Stock example (`examples/example_config.py`, DDR4_8Gb_x8 / DDR4_2400R, FRFCFS, AllBank, Open,
  RoBaRaCoCh): rc=0, 0.22 s wall time. Controller cycles 81302, avg read latency 45.2, reads 6, writes 0,
  row hits 3, misses 3, conflicts 0. Verbose timings: tCK 833 ps, nRFC 421, nREFI 9363.
- Observation: the example trace has 8 lines and mostly hits in the LLC (only 6 DRAM reads), so it is a
  smoke test only. Our traces must have footprints of at least 2 MB per core.
- Codegen rewrote 14 `dram/impl/*.cpp` files (formatting; clang-format not installed).

## 2026-12-02: Phase 1
- Traces: `python3 scripts/gen_traces.py` -> 17 traces (one per archetype x core slot), 186 MB,
  ~8 s. Seeds `BASE_SEED*1000 + arch_index*16 + slot`, sha256 recorded in traces/manifest.json.
- First calibration (16 MSHR/core): all_stream core 3 starved at the LLC (see simulator_notes).
  Switched to 32 MSHR/core. Phased segment shortened 100k -> 20k accesses so phase_change sees
  several phases within the run.
- Run length N = 1,000,000 insts/core: 4-core runs take 1.8M-3.8M controller cycles
  (36-76 epochs of 50k, 191-405 refreshes), 12-50 s wall time each.
- `python3 scripts/run_batch.py phase1 -j 10`: 33 runs, 54 s total, 0 failed.
- `python3 scripts/report_phase1.py` -> docs/tables/phase1_baseline.md. All checks pass:
  all_stream row-hit 0.988, all_random 0.000; refreshes = floor(cycles/nREFI) in every run;
  every core finished; rerunning hog_vs_victims/frfcfs gives bit-identical stats.
- Observations: every mix is bandwidth-bound (slowdowns 1.7-3.7). Stock FRFCFS (oldest-ready)
  is already fairly fair: max slowdown is within ~1.3x of the mean except in write_heavy and
  two_hogs. FRFCFS-RowHit is *better on both* WS and MS in 5 of 8 mixes.

## 2026-12-02: Phase 3
- Patch 0001 (21 lines, 4 files), setup_sim.sh, src/adaptive_qos.cpp. Compiles without warnings.
- `run_batch.py phase3 -j 10` (48 runs, ~90 s) + `report_phase3.py`: all 32 exact checks pass
  (the patch is neutral for FRFCFS/RowHit; aqos_eq == FRFCFS; aqos_eq_rowhit == FRFCFS-RowHit,
  bit-identical on all 8 mixes).
- Found and confirmed: the long waits (up to ~180k cycles) in write_heavy/two_hogs are all
  **writes** held below the high watermark, under stock FRFCFS as well. Reads never exceed
  2.4k cycles. Added read/write-split wait counters (controller stats unchanged by them).
- Spec-default AQoS weights are not better than stock FRFCFS-RowHit on any mix (see table).
- Result JSONs from commit 412e284 are stamped "-dirty" only because untracked result files
  existed during the batch; run_one.py now ignores untracked files for the stamp.

## 2026-12-02: Phase 2 (E1 oracle gap)
- Added trace seed sets 1, 2 (`gen_traces.py --seed-set k`; only random traces differ).
- 18 static arms (spec 3x3 grid x protect_rowhit {0,1}), 8 mixes, 3 seed sets = 432 runs,
  plus IPC_alone and stock baselines for seeds 1-2. The first attempt failed all 432 arm runs
  (bool params passed as 'True'), fixed in ddd75c7. The rerun took 1282 s with 12 parallel, 0 failed.
- `python3 scripts/analyze_e1.py` -> docs/tables/e1_oracle_gap.md, docs/tables/e1_arms.csv,
  figures/e1_oracle_gap.png.
- Headline (mean over mixes and seeds): oracle vs default arm WS +3.58%, HS +4.89%, MS -7.52%.
  Global-LOO arm: WS +2.07%, MS -5.56%. Seed noise of the default arm is <=0.75% WS and <=2.4% MS.
- Most of the gain comes from protect_rowhit (stock FRFCFS-RowHit alone gets most of it).
  Age threshold barely matters (reads never wait more than 2.4k cycles, so 4000 and 16000
  are identical). all_random and light_mix are identical under all 18 arms.
- Oracle minus global-LOO = 1.5 (WS) / 2.0 (MS) points on average, but mostly from one mix:
  all_stream, where the arms chosen on the other mixes lose 11% WS / 12.5% MS.
- Investigated all_stream: no starvation (uniform slowdowns 3.31-3.35, no read over the threshold).
  The row-hit rate drops 0.988 -> 0.955. A one-off ablation (/tmp, not kept) shows it needs
  protect_rowhit AND w_rowhit > 0 AND w_bpar > 0. Removing any one restores 0.988. The exact
  mechanism is not yet understood.

## 2026-12-03: E1 v2 started, then stopped (scope change)
- v2 grid (w_rowhit x w_bpar x protect_rowhit x watermarks, 24 arms; commit 54cb76a) launched as
  `run_batch.py e1v2 -j 12`. The user stopped it; 36/576 runs completed. No partial files were left
  (checked: 0 *.tmp), and no processes are still running.
- Scope reduced to a course project: FR-FCFS vs BLISS vs AdaptiveQoS (+ slowdown term), no
  tuners or refresh work. Summary of v1 as motivation: docs/oracle_gap_summary.md.

## 2026-12-03: Step B (simplified BLISS)
- src/bliss.cpp (registered as BLISS), policy `bliss` in scripts/policies.py, job list `stepb`.
- `python3 scripts/run_batch.py stepb -j 12`: 8 mixes x seed sets 0,1,2 = 24 runs, 45 s, 0 failed.
  Results in results/main/[seed<k>/]<mix>__bliss.json. FR-FCFS = existing results/baseline runs.
- `python3 scripts/report_stepb.py` -> docs/tables/stepb_bliss.md.
- BLISS vs FR-FCFS: higher WS in 20/24 (mix, seed) pairs, lower MS in only 7/24.
  Mean WS 1.597 -> 1.822, MS 3.009 -> 2.974, HS 0.388 -> 0.424.
- Sanity check passes: the streaming core in hog_vs_victims is blacklisted (98% of cycles) and is
  most often the first one blacklisted. But the random cores are blacklisted 97% of the time too:
  with 4 cores, threshold 4 catches every heavy core. See docs/simplifications.md.
- Diagnostic only (not reported as a result): threshold 16 / 64 on hog_vs_victims seed 0
  (results/diag/). Only the streaming core is blacklisted, and MS gets worse (4.72 / 3.20).

## 2026-12-03: Step C (slowdown estimator in AdaptiveQoS)
- src/adaptive_qos.cpp: per-core priority windows (1000 cycles each at the start of every 50000-cycle
  epoch), alone/shared served-read and demand-cycle counters, per-epoch estimate clamped to [1,16],
  EMA 0.5. Active only when w_slow != 0 and cores > 1. New params slow_epoch, slow_window, slow_ema,
  slow_max (spec values, not tuned). New stats slow_*.
- Policies: `aqos` is now explicitly scoring only (w_slow 0). It is identical to all earlier `aqos`
  runs, because the slowdown estimate used to be fixed at 1. `aqos_slow` = defaults (w_slow 2.0).
- Regression: `run_batch.py regress` re-ran aqos_eq, aqos_eq_rowhit and aqos on 8 mixes. 24/24
  are bit-identical (IPC, cycles, reads) to the stock FRFCFS, FRFCFS-RowHit and Phase 3 aqos runs.
- `run_batch.py stepc -j 12`: aqos and aqos_slow, 8 mixes x 3 seed sets = 48 runs, 81 s, 0 failed.
- `python3 scripts/validate_estimator.py` -> docs/tables/stepc_estimator.md,
  figures/stepc_estimator_scatter.png.
- RESULT: the estimator is poor. Mean abs error 54%, Pearson r -0.15, and it identifies the
  most-slowed core in only 1/24 mix-seed pairs. It ranks light cores as the most slowed, the opposite
  of the measured slowdowns.
- Simpler variants, evaluated offline from the same counters (not used for scheduling):
  - whole-run counts: 25% error, r -0.10;
  - with an alpha (memory-boundness) correction: 26% error, r +0.06, 11/24.
  None is usable.
- Not yet separated: mean MS is FR-FCFS 3.009, aqos 3.074, aqos_slow 2.803 (BLISS 2.974). So
  aqos_slow helps fairness despite the bad estimate. This may come from the priority windows
  themselves rather than the estimate. Untested; a "windows on, w_slow term off" run would separate
  the two.

## 2026-12-03: Step D (main comparison)
- New ablation policy `aqos_win`: priority windows and estimator on, slowdown term off
  (`slow_windows_only=True`). The default false leaves all other runs unchanged: `regress` (now also
  aqos_slow) gives 32/32 bit-identical results.
- `run_batch.py stepd -j 12`: aqos_win, 8 mixes x 3 seed sets = 24 runs, 43 s, 0 failed.
- `python3 scripts/report_main.py` -> docs/tables/stepd_main.md, figures/stepd_{ws,ms,pareto,ablation}.png.
  Write-up with interpretations: docs/results.md.
- Mean over 8 mixes (WS / MS):
  - FR-FCFS 1.597 / 3.01
  - BLISS 1.822 / 2.97
  - AQoS scoring only 1.602 / 3.07
  - windows only 1.602 / 3.05
  - AQoS + slowdown 1.685 / 2.80
- Windows alone do nothing; the slowdown term gives MS -8.0% / WS +4.6% vs scoring only, but its
  per-mix effect ranges from MS -32% (write_heavy) to +7% (all_stream).
- Since the estimator is poor (Step C), the gain comes from side effects: light cores get high
  estimates, and the large term overrides row-hit preference (row-hit 0.433 -> 0.386).
- all_random: the estimates are noise (4.2-10 for identical cores); AQoS + slowdown MS spread 0.20
  vs <= 0.01 for the other policies.

## 2026-12-03: Step E (handover)
- README rewritten: clean-checkout steps, demo, list of modified simulator files.
- `scripts/make_figures.py` regenerates all tables and figures (6 s, from results/ only), byte-identical
  to the committed ones. `--course` limits it to Steps B-D.
- `scripts/demo.py`: one mix (default write_heavy, the best case for AQoS + slowdown, labelled as such)
  under FR-FCFS vs AQoS + slowdown. 12 s, offline.
- `setup_sim.sh` now also creates the project-local venv with cmake + ninja.
- New job list `course` (171 runs): alone + FR-FCFS baselines + Steps B-D, all 3 seed sets.
- Fresh-clone test (~/aqos_fresh_test, deleted afterwards):
  - setup_sim.sh built from scratch;
  - regenerated trace manifests are identical;
  - with results/ deleted, `run_batch.py course -j 12` took 209 s with 0 failed;
  - all 171 runs have identical stats to the committed results;
  - course tables and figures are byte-identical;
  - demo ran in 12 s.
