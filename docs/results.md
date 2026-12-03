# Results: FR-FCFS vs BLISS vs AdaptiveQoS (Step D)

## Setup

- **System:** 4 cores, DDR4-2400, 1 channel, 1 rank (Ramulator 2.1, SimpleO3 frontend). 1M
  instructions per core.
- **Workloads:** 8 synthetic mixes (scripts/common.py), each with 3 trace seed sets (0, 1, 2).
- **Metrics:**
  - WS = Σ IPC_shared/IPC_alone, HS = harmonic speedup, MS = max IPC_alone/IPC_shared.
  - IPC_alone comes from single-core FR-FCFS runs.
- **No tuning:** every parameter of every policy is the value given in the project spec. Nothing
  was tuned on these mixes.
- **Policies:**

  | policy | what it is |
  |---|---|
  | FR-FCFS | Ramulator stock `FRFCFS`: the oldest timing-ready request first. Note: no row-hit preference. |
  | BLISS | Simplified blacklisting scheduler; differences from the paper in docs/simplifications.md. |
  | AQoS scoring only | Row-hit, bank, age and bank-parallelism score plus the starvation override (w_slow 0). |
  | AQoS + windows only | Ablation: priority windows and estimator running, but the slowdown term left out of the score. |
  | AQoS + slowdown | Scoring plus w_slow·(estimated slowdown − 1), w_slow = 2.0. |

- **Reproduce:** `python3 scripts/report_main.py` writes the table and figures 1–4, and
  `python3 scripts/validate_estimator.py` writes figure 5.

**Seed-set caveat.** Only the *random* traces change between seed sets; the streaming, strided
and phased traces are the same in every set. So all_stream shows zero spread, and the spreads
below understate real workload variation.

## 1. Table: docs/tables/stepd_main.md

Mean over the 8 mixes. ± is half the range over the 3 seed sets.

| policy | WS | MS | HS | row-hit | read latency (cycles) |
|---|---|---|---|---|---|
| FR-FCFS | 1.597 ±0.001 | 3.01 ±0.01 | 0.388 | 0.416 | 213 |
| BLISS | **1.822** ±0.003 | 2.97 ±0.00 | **0.424** | 0.413 | 213 |
| AQoS scoring only | 1.602 ±0.002 | 3.07 ±0.01 | 0.387 | 0.433 | 211 |
| AQoS + windows only | 1.602 ±0.003 | 3.05 ±0.01 | 0.388 | 0.431 | 211 |
| AQoS + slowdown | 1.685 ±0.009 | **2.80** ±0.04 | 0.416 | 0.386 | 207 |

- **What happened.**
  - BLISS has the best throughput: WS +14% over FR-FCFS.
  - AQoS + slowdown has the best fairness: MS −7% vs FR-FCFS and −6% vs BLISS. It beats BLISS
    on MS in 16/24 mix-seed pairs but on WS in only 7/24.
  - AQoS scoring only is no better than FR-FCFS (WS +0.3%, MS +2%).
- **Why.** Both fairness mechanisms in our 4-core setup end up favouring light and random cores
  over the row-hit-heavy streaming cores (sections 2–4). BLISS does it more aggressively, which
  pays off in throughput. Scoring alone only reorders requests for locality, which FR-FCFS mostly
  gets anyway.
- **Generalization.** The ±-spreads are tiny compared with the differences between policies, so
  the ranking is robust *on these mixes*. It is only 8 synthetic 4-core mixes on one channel,
  though; we would not claim the same ranking for real applications or larger systems.

## 2. Bar charts: figures/stepd_ws.png and figures/stepd_ms.png

![WS](../figures/stepd_ws.png)
![MS](../figures/stepd_ms.png)

- **What happened.**
  - BLISS has the highest WS in 5 of 8 mixes, by up to +52% over FR-FCFS on light_mix.
  - AQoS + slowdown has the highest WS in two_hogs, and BLISS loses to FR-FCFS on all_stream.
  - AQoS + slowdown cuts MS most on write_heavy (3.86 → 2.64 vs scoring only) and light_mix
    (2.76 → 2.02).
  - AQoS + slowdown is *worse* than FR-FCFS on MS in hog_vs_victims, all_stream, all_random and
    balanced.
  - all_stream is the one mix where every fairness policy loses throughput (BLISS −7% WS,
    AQoS + slowdown −4%).
- **Why.**
  - Where the most-slowed core is a random or light core (write_heavy, light_mix, two_hogs),
    taking priority away from streaming cores helps it.
  - Where the streaming core ends up the most slowed (hog_vs_victims, AQoS + slowdown: stream
    2.15 → 2.88, per-core seed 0), the same shift makes MS worse.
  - In all_stream every core is a streamer, so the only effect is lost row hits (row-hit rate
    0.988 → 0.959 for BLISS).
- **Generalization.** Whether either policy improves fairness depends on *which* core type is the
  most slowed. Neither one wins on every mix, and that is the honest conclusion.

## 3. Pareto plot: figures/stepd_pareto.png

![Pareto](../figures/stepd_pareto.png)

- **What happened.**
  - On the 8-mix mean no policy dominates. BLISS is furthest right (best WS) and AQoS + slowdown
    is lowest (best MS).
  - FR-FCFS, scoring only and windows only sit together at the top left: worst on both.
  - Per mix (mean of seeds), AQoS + slowdown is on the frontier in write_heavy, phase_change and
    light_mix (lowest MS), and it dominates every other policy in two_hogs.
  - BLISS is on the frontier (highest WS) in hog_vs_victims, write_heavy, balanced,
    phase_change and light_mix.
  - FR-FCFS has the lowest MS in hog_vs_victims and balanced.
- **Why.** The two policies trade off differently. BLISS's blacklist is a strong, binary
  demotion of every intensive core, so light cores run nearly unimpeded and WS gains most. The
  slowdown term is a graded score adjustment, so it ranks the intensive cores against each other
  as well, which helps the worst core more than it helps the total.
- **Generalization.** A two-point frontier from 8 mixes is a weak basis for a general claim. What
  the data does support is that "fair" and "fast" pull apart even in 4-core systems.
- **Note on the plot.** In all_stream and all_random the FR-FCFS, scoring-only and windows-only
  dots overlap, because they are numerically almost identical.

## 4. Ablation: figures/stepd_ablation.png

![Ablation](../figures/stepd_ablation.png)

- **What happened.**
  - Turning on only the priority windows changes almost nothing: mean WS +0.0%, MS −0.7%, every
    mix within ±2%.
  - Adding the slowdown term gives mean WS +4.6% and MS −8.0% vs scoring only, but with large
    per-mix swings: MS −32% on write_heavy and −27% on light_mix, but +7% on all_stream and
    +6% on all_random.
  - So the effect comes from the term itself, not from the windows.
- **Why.**
  We see two effects in the per-core data:
  - **(a) Light cores are favoured.** Light cores get among the highest estimates in every mix
    that has one (e.g. light_mix 4.1–4.6 vs strided 2.7), so their requests are favoured.
  - **(b) The term overrides row-hit preference.** It is often larger than the row-hit weight:
    2·(est − 1) ranges from about 1 to over 10 points vs w_rowhit = 4. Row-hit drops from 0.433 to 0.386, and that costs
    streaming cores, which live on row hits, the most. In balanced the streaming core has the
    *highest* heavy-core estimate (4.2) and still slows 2.26 → 3.40, so this is effect (b), not
    a deliberate demotion.
  - **(c) In all_random the estimates are noise.** All four cores are identical, yet their final
    estimates range from 4.2 to 10. Prioritizing on noise makes MS worse. The MS seed spread is
    0.20 there, against ≤ 0.01 for every other policy.
- **Generalization.**
  - The slowdown term helps *on average*, but it is not doing what it was designed for: tracking
    which core is actually the most slowed (section 5).
  - The improvement comes from side effects (favouring light cores, giving up row-hit locality)
    that happen to suit most of our mixes.
  - It would not reliably transfer to workloads where streamers are the victims.

## 5. Estimator accuracy: figures/stepc_estimator_scatter.png

![Estimator](../figures/stepc_estimator_scatter.png)

- **What happened.**
  - The estimate used by the scheduler has a mean absolute error of 54% against measured
    slowdown, Pearson r = −0.15.
  - It names the most-slowed core in only 1 of 24 mix-seed pairs.
  - Simpler variants computed from the same counters (whole-run counts; an alpha correction for
    memory-boundness) reduce the error to about 25% but still have r ≈ 0.
- **Why.**
  - A 1000-cycle priority window is not "running alone": the read queue is still full of the
    other cores' requests and the banks are busy with them, so the alone rate is not a clean
    baseline.
  - Memory service rate also ignores how much of a core's time is computation. That is why light
    cores, whose reads are slowed a lot but whose IPC barely is, get the highest estimates.
  - This is our explanation; we did not run a dedicated experiment to prove it.
- **Generalization.**
  - This result (the estimator does not work in this configuration) is a negative result that we
    expect to hold more broadly for short windows and few cores.
  - Published estimators of this kind use longer and more carefully designed sampling periods.
    We did not test those.

## Summary

- **Plainly:** AQoS + slowdown gives the best average fairness (MS 2.80 vs 2.97 for BLISS and
  3.01 for FR-FCFS) at 1.685 WS, well below BLISS's 1.822.
- **But not for the stated reason:** the gain does not come from accurate slowdown estimates.
  The estimator is poor, so the gain comes from favouring light cores and giving up row-hit
  locality.
- **Where we do not beat BLISS:**
  - WS in 5 of 8 mixes: hog_vs_victims, write_heavy, balanced, phase_change, light_mix.
  - MS in hog_vs_victims and all_random.
  - Per mix-seed pair, we beat BLISS on MS in 16/24 and on WS in 7/24.
