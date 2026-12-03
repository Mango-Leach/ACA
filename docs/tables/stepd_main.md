# Step D: main comparison

8 mixes x seed sets (0, 1, 2), 1,000,000 instructions per core, 4 cores, DDR4-2400, 1 channel. Cells: mean over the 3 seed sets ± half the min..max range. WS / HS: higher is better. MS (max slowdown) and read latency (controller cycles): lower is better.
No parameter of any policy was tuned on these mixes (all values are the project-spec values).

## Mean over all 8 mixes

| policy | WS | MS | HS | row-hit | read latency |
|---|---|---|---|---|---|
| FR-FCFS | 1.597 ±0.001 | 3.01 ±0.01 | 0.388 ±0.000 | 0.416 ±0.001 | 213 ±0 |
| BLISS | 1.822 ±0.003 | 2.97 ±0.00 | 0.424 ±0.001 | 0.413 ±0.000 | 213 ±0 |
| AQoS scoring only | 1.602 ±0.002 | 3.07 ±0.01 | 0.387 ±0.001 | 0.433 ±0.001 | 211 ±0 |
| AQoS + windows only | 1.602 ±0.003 | 3.05 ±0.01 | 0.388 ±0.001 | 0.431 ±0.000 | 211 ±0 |
| AQoS + slowdown | 1.685 ±0.009 | 2.80 ±0.04 | 0.416 ±0.002 | 0.386 ±0.003 | 207 ±1 |

Here ± is the range over seed sets of the 8-mix mean.

## Per mix

| mix | policy | WS | MS | HS | row-hit | read latency |
|---|---|---|---|---|---|---|
| hog_vs_victims | FR-FCFS | 1.723 ±0.003 | 2.63 ±0.02 | 0.420 ±0.001 | 0.402 ±0.003 | 209 ±0 |
| hog_vs_victims | BLISS | 1.947 ±0.008 | 2.74 ±0.02 | 0.437 ±0.001 | 0.404 ±0.001 | 208 ±0 |
| hog_vs_victims | AQoS scoring only | 1.741 ±0.000 | 2.79 ±0.02 | 0.421 ±0.001 | 0.455 ±0.002 | 203 ±1 |
| hog_vs_victims | AQoS + windows only | 1.740 ±0.008 | 2.74 ±0.01 | 0.422 ±0.001 | 0.448 ±0.004 | 204 ±1 |
| hog_vs_victims | AQoS + slowdown | 1.815 ±0.019 | 2.84 ±0.04 | 0.443 ±0.005 | 0.345 ±0.006 | 211 ±0 |
| all_stream | FR-FCFS | 1.349 ±0.000 | 2.97 ±0.00 | 0.337 ±0.000 | 0.988 ±0.000 | 157 ±0 |
| all_stream | BLISS | 1.252 ±0.000 | 3.21 ±0.00 | 0.313 ±0.000 | 0.959 ±0.000 | 168 ±0 |
| all_stream | AQoS scoring only | 1.349 ±0.000 | 2.98 ±0.00 | 0.337 ±0.000 | 0.988 ±0.000 | 157 ±0 |
| all_stream | AQoS + windows only | 1.353 ±0.000 | 2.97 ±0.00 | 0.338 ±0.000 | 0.984 ±0.000 | 156 ±0 |
| all_stream | AQoS + slowdown | 1.300 ±0.000 | 3.19 ±0.00 | 0.325 ±0.000 | 0.973 ±0.000 | 162 ±0 |
| all_random | FR-FCFS | 1.524 ±0.001 | 2.63 ±0.00 | 0.381 ±0.000 | 0.000 ±0.000 | 244 ±0 |
| all_random | BLISS | 1.524 ±0.001 | 2.63 ±0.00 | 0.381 ±0.000 | 0.000 ±0.000 | 243 ±0 |
| all_random | AQoS scoring only | 1.524 ±0.000 | 2.63 ±0.00 | 0.381 ±0.000 | 0.000 ±0.000 | 244 ±0 |
| all_random | AQoS + windows only | 1.524 ±0.001 | 2.63 ±0.00 | 0.381 ±0.000 | 0.000 ±0.000 | 243 ±0 |
| all_random | AQoS + slowdown | 1.526 ±0.015 | 2.77 ±0.10 | 0.381 ±0.004 | 0.000 ±0.000 | 213 ±1 |
| write_heavy | FR-FCFS | 1.679 ±0.010 | 3.73 ±0.02 | 0.395 ±0.002 | 0.632 ±0.001 | 281 ±1 |
| write_heavy | BLISS | 1.882 ±0.014 | 3.88 ±0.00 | 0.417 ±0.002 | 0.632 ±0.001 | 281 ±1 |
| write_heavy | AQoS scoring only | 1.670 ±0.012 | 3.86 ±0.02 | 0.391 ±0.003 | 0.637 ±0.002 | 283 ±1 |
| write_heavy | AQoS + windows only | 1.665 ±0.012 | 3.87 ±0.02 | 0.389 ±0.002 | 0.639 ±0.001 | 282 ±0 |
| write_heavy | AQoS + slowdown | 1.738 ±0.008 | 2.64 ±0.07 | 0.431 ±0.003 | 0.588 ±0.001 | 270 ±1 |
| balanced | FR-FCFS | 1.535 ±0.002 | 3.06 ±0.01 | 0.374 ±0.001 | 0.372 ±0.001 | 213 ±0 |
| balanced | BLISS | 1.763 ±0.002 | 3.20 ±0.00 | 0.391 ±0.000 | 0.375 ±0.003 | 213 ±0 |
| balanced | AQoS scoring only | 1.545 ±0.006 | 3.25 ±0.02 | 0.371 ±0.002 | 0.433 ±0.004 | 206 ±1 |
| balanced | AQoS + windows only | 1.548 ±0.003 | 3.18 ±0.00 | 0.373 ±0.001 | 0.426 ±0.001 | 206 ±0 |
| balanced | AQoS + slowdown | 1.561 ±0.015 | 3.18 ±0.21 | 0.381 ±0.007 | 0.308 ±0.020 | 218 ±2 |
| phase_change | FR-FCFS | 1.777 ±0.001 | 2.66 ±0.02 | 0.440 ±0.001 | 0.378 ±0.001 | 183 ±0 |
| phase_change | BLISS | 2.055 ±0.003 | 2.40 ±0.01 | 0.495 ±0.001 | 0.375 ±0.002 | 181 ±0 |
| phase_change | AQoS scoring only | 1.780 ±0.005 | 2.65 ±0.03 | 0.440 ±0.002 | 0.388 ±0.003 | 182 ±0 |
| phase_change | AQoS + windows only | 1.777 ±0.005 | 2.62 ±0.04 | 0.440 ±0.002 | 0.384 ±0.004 | 182 ±1 |
| phase_change | AQoS + slowdown | 1.839 ±0.021 | 2.37 ±0.11 | 0.458 ±0.004 | 0.336 ±0.005 | 188 ±5 |
| two_hogs | FR-FCFS | 1.349 ±0.003 | 3.63 ±0.02 | 0.318 ±0.000 | 0.555 ±0.001 | 234 ±0 |
| two_hogs | BLISS | 1.361 ±0.006 | 3.64 ±0.02 | 0.320 ±0.001 | 0.562 ±0.001 | 232 ±1 |
| two_hogs | AQoS scoring only | 1.362 ±0.003 | 3.68 ±0.01 | 0.318 ±0.000 | 0.563 ±0.002 | 232 ±0 |
| two_hogs | AQoS + windows only | 1.363 ±0.004 | 3.66 ±0.01 | 0.319 ±0.001 | 0.564 ±0.001 | 231 ±0 |
| two_hogs | AQoS + slowdown | 1.412 ±0.005 | 3.41 ±0.05 | 0.340 ±0.002 | 0.537 ±0.006 | 228 ±0 |
| light_mix | FR-FCFS | 1.843 ±0.001 | 2.76 ±0.00 | 0.439 ±0.000 | 0.000 ±0.000 | 181 ±0 |
| light_mix | BLISS | 2.792 ±0.004 | 2.09 ±0.00 | 0.642 ±0.001 | 0.000 ±0.000 | 175 ±0 |
| light_mix | AQoS scoring only | 1.844 ±0.001 | 2.76 ±0.00 | 0.440 ±0.000 | 0.000 ±0.000 | 181 ±0 |
| light_mix | AQoS + windows only | 1.846 ±0.002 | 2.74 ±0.01 | 0.441 ±0.001 | 0.000 ±0.000 | 180 ±0 |
| light_mix | AQoS + slowdown | 2.285 ±0.057 | 2.02 ±0.03 | 0.567 ±0.012 | 0.000 ±0.000 | 167 ±1 |

## Wins per (mix, seed) pair versus FR-FCFS

| policy | higher WS | lower MS | both |
|---|---|---|---|
| BLISS | 20/24 | 7/24 | 7/24 |
| AQoS scoring only | 16/24 | 5/24 | 4/24 |
| AQoS + windows only | 18/24 | 11/24 | 9/24 |
| AQoS + slowdown | 19/24 | 13/24 | 13/24 |

## AQoS + slowdown versus BLISS, per (mix, seed) pair

AQoS + slowdown has higher WS than BLISS in 7/24 pairs and lower MS in 16/24.
