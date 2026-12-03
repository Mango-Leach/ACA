# E1 (grid v1): oracle gap of static parameters

18 static arms = age_threshold (1000, 4000, 16000) x watermarks ((0.2, 0.5), (0.4, 0.8), (0.6, 0.9)) x protect_rowhit {0,1}; other weights at spec defaults. Default arm = `t4000_w0.4-0.8_p0`. Seed sets (0, 1, 2). N = 1,000,000 insts/core.

An oracle arm shown as `(all tied)` means every arm gives the same value for that mix (the arm name is then meaningless).

Gains vs the default arm (WS/HS: +% better; MS: % reduction). `oracle` is in-sample by construction; `global (LOO)` picks one arm on the other 7 mixes; `transfer` uses the seed-0 oracle arm on seeds 1-2.


## Objective: WS

| mix | default (s0) | oracle arm (s0) | oracle gain, mean [min,max] over seeds | global LOO gain | transfer gain (s1,s2) | FRFCFS-RowHit gain | default spread across seeds |
|---|---|---|---|---|---|---|---|
| hog_vs_victims | 1.740 | `t1000_w0.2-0.5_p1` | +8.25% [+8.11, +8.39] | +8.04% [+7.77, +8.34] | +8.34%, +8.24% | +7.50% [+6.92, +7.98] | 0.03% |
| all_stream | 1.349 | `t1000_w0.2-0.5_p0` | +0.00% [+0.00, +0.00] | -10.95% [-10.95, -10.95] | +0.00%, +0.00% | -0.45% [-0.45, -0.45] | 0.00% |
| all_random | 1.525 | (all tied) | +0.00% [+0.00, +0.00] | +0.00% [+0.00, +0.00] | +0.00%, +0.00% | +0.01% [-0.05, +0.04] | 0.05% |
| write_heavy | 1.699 | `t1000_w0.6-0.9_p1` | +5.07% [+4.92, +5.33] | +4.69% [+4.01, +5.33] | +5.33%, +4.49% | +2.48% [+2.24, +2.76] | 0.30% |
| balanced | 1.546 | `t4000_w0.2-0.5_p1` | +7.93% [+7.47, +8.38] | +7.93% [+7.47, +8.38] | +7.04%, +8.38% | +6.31% [+5.70, +7.22] | 0.75% |
| phase_change | 1.785 | `t4000_w0.2-0.5_p1` | +1.96% [+1.81, +2.13] | +1.91% [+1.69, +2.13] | +1.81%, +2.13% | +1.74% [+1.22, +2.06] | 0.58% |
| two_hogs | 1.360 | `t4000_w0.4-0.8_p1` | +5.46% [+5.03, +5.79] | +4.93% [+4.54, +5.69] | +4.97%, +5.79% | +4.48% [+3.88, +5.05] | 0.20% |
| light_mix | 1.845 | (all tied) | +0.00% [+0.00, +0.00] | +0.00% [+0.00, +0.00] | +0.00%, +0.00% | -0.04% [-0.08, -0.01] | 0.06% |

**WS averaged over mixes and seeds:** oracle +3.58%, global-LOO +2.07%, oracle minus global = 1.51 points (what an ideal per-mix tuner could add).
- seed 0: best in-sample global arm over all 8 mixes = `t4000_w0.4-0.8_p1`
- seed 1: best in-sample global arm over all 8 mixes = `t1000_w0.6-0.9_p1`
- seed 2: best in-sample global arm over all 8 mixes = `t16000_w0.4-0.8_p1`

## Objective: HS

| mix | default (s0) | oracle arm (s0) | oracle gain, mean [min,max] over seeds | global LOO gain | transfer gain (s1,s2) | FRFCFS-RowHit gain | default spread across seeds |
|---|---|---|---|---|---|---|---|
| hog_vs_victims | 0.421 | `t1000_w0.2-0.5_p1` | +10.62% [+10.27, +10.83] | +10.22% [+9.94, +10.51] | +10.51%, +10.83% | +9.85% [+9.46, +10.15] | 0.35% |
| all_stream | 0.337 | `t1000_w0.2-0.5_p0` | +0.00% [+0.00, +0.00] | -10.95% [-10.95, -10.95] | +0.00%, +0.00% | -0.45% [-0.45, -0.45] | 0.00% |
| all_random | 0.381 | (all tied) | +0.00% [+0.00, +0.00] | +0.00% [+0.00, +0.00] | +0.00%, +0.00% | +0.01% [-0.05, +0.04] | 0.05% |
| write_heavy | 0.400 | `t1000_w0.6-0.9_p1` | +7.78% [+7.65, +7.86] | +6.61% [+6.11, +7.19] | +7.86%, +7.50% | +4.87% [+4.61, +5.27] | 0.09% |
| balanced | 0.372 | `t4000_w0.2-0.5_p1` | +10.68% [+10.24, +11.14] | +10.54% [+9.85, +11.10] | +10.11%, +11.14% | +9.55% [+9.01, +10.46] | 0.81% |
| phase_change | 0.442 | `t4000_w0.2-0.5_p1` | +2.04% [+1.84, +2.39] | +1.95% [+1.73, +2.27] | +1.89%, +2.39% | +1.79% [+1.07, +2.25] | 0.79% |
| two_hogs | 0.319 | `t4000_w0.4-0.8_p1` | +7.99% [+7.57, +8.30] | +7.10% [+6.74, +7.33] | +7.44%, +8.10% | +6.99% [+6.23, +7.52] | 0.12% |
| light_mix | 0.440 | (all tied) | +0.00% [+0.00, +0.00] | +0.00% [+0.00, +0.00] | +0.00%, +0.00% | -0.05% [-0.14, -0.01] | 0.13% |

**HS averaged over mixes and seeds:** oracle +4.89%, global-LOO +3.18%, oracle minus global = 1.71 points (what an ideal per-mix tuner could add).
- seed 0: best in-sample global arm over all 8 mixes = `t4000_w0.6-0.9_p1`
- seed 1: best in-sample global arm over all 8 mixes = `t1000_w0.6-0.9_p1`
- seed 2: best in-sample global arm over all 8 mixes = `t1000_w0.4-0.8_p1`

## Objective: MS

| mix | default (s0) | oracle arm (s0) | oracle gain, mean [min,max] over seeds | global LOO gain | transfer gain (s1,s2) | FRFCFS-RowHit gain | default spread across seeds |
|---|---|---|---|---|---|---|---|
| hog_vs_victims | 2.771 | `t1000_w0.2-0.5_p1` | +16.01% [+15.55, +16.62] | +15.91% [+15.27, +16.62] | +15.19%, +16.62% | +15.92% [+15.51, +16.44] | 1.20% |
| all_stream | 2.977 | `t1000_w0.2-0.5_p0` | +0.00% [+0.00, +0.00] | -12.49% [-12.49, -12.49] | +0.00%, +0.00% | -0.24% [-0.24, -0.24] | 0.00% |
| all_random | 2.630 | (all tied) | +0.00% [+0.00, +0.00] | +0.00% [+0.00, +0.00] | +0.00%, +0.00% | -0.10% [-0.24, +0.04] | 0.08% |
| write_heavy | 3.721 | `t16000_w0.6-0.9_p1` | +15.07% [+14.49, +15.54] | +13.05% [+11.71, +14.04] | +13.84%, +15.50% | +11.71% [+11.37, +12.27] | 0.98% |
| balanced | 3.234 | `t4000_w0.2-0.5_p1` | +16.23% [+15.97, +16.70] | +15.98% [+15.21, +16.70] | +16.70%, +15.82% | +19.58% [+18.99, +20.29] | 1.02% |
| phase_change | 2.618 | `t4000_w0.2-0.5_p0` | +1.37% [+0.00, +3.01] | +1.16% [-0.64, +3.01] | +0.00%, +0.00% | +0.12% [-2.21, +1.75] | 2.43% |
| two_hogs | 3.663 | `t1000_w0.4-0.8_p1` | +11.46% [+11.09, +11.76] | +10.85% [+10.60, +11.23] | +10.03%, +11.38% | +10.96% [+10.04, +11.55] | 0.90% |
| light_mix | 2.762 | (all tied) | +0.00% [+0.00, +0.00] | +0.00% [+0.00, +0.00] | +0.00%, +0.00% | -0.03% [-0.26, +0.10] | 0.34% |

**MS averaged over mixes and seeds:** oracle +7.52%, global-LOO +5.56%, oracle minus global = 1.96 points (what an ideal per-mix tuner could add).
- seed 0: best in-sample global arm over all 8 mixes = `t16000_w0.6-0.9_p1`
- seed 1: best in-sample global arm over all 8 mixes = `t4000_w0.6-0.9_p1`
- seed 2: best in-sample global arm over all 8 mixes = `t1000_w0.6-0.9_p1`

## Oracle arm per mix and objective (seed sets 0 / 1 / 2)

| mix | WS | HS | MS |
|---|---|---|---|
| hog_vs_victims | t1000_w0.2-0.5_p1 / t4000_w0.2-0.5_p1 / t1000_w0.2-0.5_p1 | t1000_w0.2-0.5_p1 / t4000_w0.2-0.5_p1 / t1000_w0.2-0.5_p1 | t1000_w0.2-0.5_p1 / t4000_w0.2-0.5_p1 / t1000_w0.2-0.5_p1 |
| all_stream | t1000_w0.2-0.5_p0 / t1000_w0.2-0.5_p0 / t1000_w0.2-0.5_p0 | t1000_w0.2-0.5_p0 / t1000_w0.2-0.5_p0 / t1000_w0.2-0.5_p0 | t1000_w0.2-0.5_p0 / t1000_w0.2-0.5_p0 / t1000_w0.2-0.5_p0 |
| all_random | t1000_w0.2-0.5_p0 / t1000_w0.2-0.5_p0 / t1000_w0.2-0.5_p0 | t1000_w0.2-0.5_p0 / t1000_w0.2-0.5_p0 / t1000_w0.2-0.5_p0 | t1000_w0.2-0.5_p0 / t1000_w0.2-0.5_p0 / t1000_w0.2-0.5_p0 |
| write_heavy | t1000_w0.6-0.9_p1 / t1000_w0.6-0.9_p1 / t16000_w0.4-0.8_p1 | t1000_w0.6-0.9_p1 / t1000_w0.6-0.9_p1 / t16000_w0.6-0.9_p1 | t16000_w0.6-0.9_p1 / t1000_w0.6-0.9_p1 / t1000_w0.6-0.9_p1 |
| balanced | t4000_w0.2-0.5_p1 / t1000_w0.2-0.5_p1 / t4000_w0.2-0.5_p1 | t4000_w0.2-0.5_p1 / t1000_w0.2-0.5_p1 / t4000_w0.2-0.5_p1 | t4000_w0.2-0.5_p1 / t4000_w0.2-0.5_p1 / t1000_w0.2-0.5_p1 |
| phase_change | t4000_w0.2-0.5_p1 / t4000_w0.2-0.5_p1 / t4000_w0.2-0.5_p1 | t4000_w0.2-0.5_p1 / t4000_w0.2-0.5_p1 / t4000_w0.2-0.5_p1 | t4000_w0.2-0.5_p0 / t4000_w0.2-0.5_p1 / t1000_w0.2-0.5_p1 |
| two_hogs | t4000_w0.4-0.8_p1 / t16000_w0.4-0.8_p1 / t4000_w0.4-0.8_p1 | t4000_w0.4-0.8_p1 / t16000_w0.4-0.8_p1 / t4000_w0.4-0.8_p1 | t1000_w0.4-0.8_p1 / t16000_w0.4-0.8_p1 / t4000_w0.4-0.8_p1 |
| light_mix | t1000_w0.2-0.5_p0 / t1000_w0.2-0.5_p0 / t1000_w0.2-0.5_p0 | t1000_w0.2-0.5_p0 / t1000_w0.2-0.5_p0 / t1000_w0.2-0.5_p0 | t1000_w0.2-0.5_p0 / t1000_w0.2-0.5_p0 / t1000_w0.2-0.5_p0 |
