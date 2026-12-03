# Oracle-gap study: what we found and why we stopped (motivation for the project)

**Setup (v1, complete).** AdaptiveQoS with the spec's default weights, swept over the spec's
tuning knobs, **age threshold {1000, 4000, 16000} x write watermarks {(0.2,0.5), (0.4,0.8),
(0.6,0.9)}**, plus one extra switch, `protect_rowhit` (never precharge a row that has an older
pending hit, the rule of stock FRFCFS-RowHit). That is 18 static arms x 8 four-core mixes x 3 trace
seed sets = 432 runs of 1M instructions/core. Raw data: `results/e1/`, `docs/tables/e1_arms.csv`;
analysis: `scripts/analyze_e1.py`, `docs/tables/e1_oracle_gap.md`, `figures/e1_oracle_gap.png`.

**Finding 1: the spec's tuning knobs barely matter.** Over the 9 spec arms (protect off), the
spread between the best and worst arm, as min-max over the 3 seeds, is:

| mix | WS spread | max-slowdown spread |
|---|---|---|
| hog_vs_victims | 0.1-1.0% | 0.0-0.4% |
| all_stream, all_random, light_mix | 0.0% | 0.0% |
| balanced | 0.2-0.4% | 0.1-0.8% |
| phase_change | 0.0-0.3% | 0.8-1.3% |
| two_hogs | 4.2-4.5% | 3.6-4.5% |
| write_heavy | 8.1-8.9% | 11.5-11.9% |

The **age threshold** is almost inert: reads never waited more than about 2.4k cycles, so
thresholds 4000 and 16000 gave identical WS and MS in 115 of 144 matched cases. The **watermarks**
matter only in the two mixes that generate DRAM writes (write_heavy, two_hogs). Averaged over all
mixes and seeds, moving either knob changes WS by at most 1.3% and MS by at most 2%.

**Finding 2: the large effects come from a different knob, in both directions.** Turning
`protect_rowhit` on (same age/watermarks, mean over 9 pairs and 3 seeds) changes WS/MS by:
hog_vs_victims +8.3% / -15.4%, balanced +7.7% / -16.0%, two_hogs +5.1% / -10.8%,
write_heavy +4.3% / -12.2%, phase_change +1.9% / -1.2%, all_random and light_mix 0, but
**all_stream -10.9% WS / +12.5% MS (worse)**. In all_stream the row-hit rate drops from 0.988 to
0.955. A small ablation showed this needs protect_rowhit AND w_rowhit > 0 AND w_bpar > 0 together;
the exact mechanism was not resolved. Stock FRFCFS-RowHit (protection with age-only scoring) gets
most of the gain without that loss.

**Size of the oracle gap.** Versus the spec default arm, the best arm per mix gains +3.6% WS and
-7.5% max slowdown on average (seed noise of the default arm: <=0.75% WS, <=2.4% MS). One fixed
arm chosen leave-one-mix-out gets +2.1% / -5.6%. Apart from all_stream, an ideal per-mix tuner
adds only about 0.2 WS points over that fixed arm.

**Why v2 was started.** To test whether a grid of the knobs that *did* matter (`w_rowhit` x
`w_bpar` x `protect_rowhit` x watermarks, 24 arms, age threshold fixed at 4000) leaves enough
per-mix headroom to justify an online tuner.

**Why we stopped.** The course-project scope was reduced (2026-12-03): no online tuners, no
refresh-aware manager, no E5-E10. The v1 result is the motivation instead. Fixed parameter tuning
buys little, so the project targets **fairness directly** with a per-core slowdown term, compared
against FR-FCFS and BLISS. v2 was stopped after 36 of 576 runs. Those 36 result files are kept in
`results/e1v2/` for the record, but they are **incomplete and are not analysed or used anywhere**.
