# Step C: slowdown estimator accuracy

Measured slowdown = IPC_alone / IPC_shared. 8 mixes x 3 seed sets x 4 cores = 96 points, from the AdaptiveQoS + slowdown runs (w_slow 2.0, epoch 50000, window 1000, EMA 0.5, clamp [1,16]; fixed, not tuned).

| estimate | mean abs error | mean signed error | Pearson r | most-slowed core identified |
|---|---|---|---|---|
| spec | 54.2% | +30.4% | -0.15 | 1/24 |
| cum | 25.2% | -20.1% | -0.10 | 3/24 |
| cum+alpha | 26.1% | -25.1% | +0.06 | 11/24 |

`spec` is the estimator the scheduler used. `cum` and `cum+alpha` are simpler / corrected variants computed offline from the same runs' counters (see script docstring).

## Per core (mean over 3 seed sets)

| mix | core | trace | measured | spec | cum | cum+alpha | alpha |
|---|---|---|---|---|---|---|---|
| hog_vs_victims | 0 | stream | 2.84 | 2.32 | 1.74 | 1.74 | 1.00 |
| hog_vs_victims | 1 | random | 2.21 | 2.46 | 1.78 | 1.77 | 0.98 |
| hog_vs_victims | 2 | random | 2.12 | 2.48 | 1.83 | 1.81 | 0.98 |
| hog_vs_victims | 3 | light | 1.85 | 2.63 | 2.05 | 1.65 | 0.62 |
| all_stream | 0 | stream | 3.19 | 2.26 | 1.74 | 1.61 | 0.82 |
| all_stream | 1 | stream | 3.02 | 2.29 | 1.80 | 1.64 | 0.80 |
| all_stream | 2 | stream | 3.14 | 2.22 | 1.78 | 1.64 | 0.81 |
| all_stream | 3 | stream | 2.97 | 2.33 | 1.77 | 1.59 | 0.77 |
| all_random | 0 | random | 2.56 | 5.87 | 2.50 | 2.49 | 0.99 |
| all_random | 1 | random | 2.67 | 5.91 | 2.59 | 2.58 | 0.99 |
| all_random | 2 | random | 2.66 | 5.91 | 2.61 | 2.60 | 0.99 |
| all_random | 3 | random | 2.63 | 5.92 | 2.55 | 2.54 | 0.99 |
| write_heavy | 0 | rwmix | 2.27 | 1.57 | 1.51 | 1.51 | 1.00 |
| write_heavy | 1 | rwmix | 2.27 | 1.55 | 1.51 | 1.51 | 1.00 |
| write_heavy | 2 | random | 2.64 | 1.82 | 1.36 | 1.34 | 0.95 |
| write_heavy | 3 | light | 2.10 | 1.95 | 1.59 | 1.26 | 0.45 |
| balanced | 0 | stream | 3.18 | 3.93 | 2.00 | 1.99 | 1.00 |
| balanced | 1 | random | 2.73 | 3.69 | 2.09 | 2.06 | 0.98 |
| balanced | 2 | strided | 2.48 | 3.35 | 1.98 | 1.98 | 1.00 |
| balanced | 3 | light | 2.11 | 4.45 | 2.26 | 1.77 | 0.61 |
| phase_change | 0 | phased | 2.21 | 2.41 | 1.75 | 1.74 | 0.99 |
| phase_change | 1 | random | 2.08 | 2.58 | 1.69 | 1.66 | 0.96 |
| phase_change | 2 | phased | 2.35 | 2.40 | 1.78 | 1.77 | 0.99 |
| phase_change | 3 | light | 2.09 | 2.94 | 1.98 | 1.57 | 0.58 |
| two_hogs | 0 | stream | 3.41 | 1.64 | 1.55 | 1.55 | 1.00 |
| two_hogs | 1 | rwmix | 2.07 | 1.61 | 1.56 | 1.55 | 0.99 |
| two_hogs | 2 | random | 3.19 | 1.86 | 1.52 | 1.46 | 0.88 |
| two_hogs | 3 | random | 3.11 | 1.85 | 1.63 | 1.55 | 0.88 |
| light_mix | 0 | light | 1.66 | 4.50 | 2.20 | 1.80 | 0.66 |
| light_mix | 1 | light | 1.67 | 4.23 | 2.12 | 1.75 | 0.67 |
| light_mix | 2 | random | 1.70 | 4.09 | 1.62 | 1.61 | 0.99 |
| light_mix | 3 | strided | 2.02 | 2.66 | 2.08 | 2.08 | 1.00 |
