# Step B: simplified BLISS vs FR-FCFS

8 mixes x seed sets (0, 1, 2), 1,000,000 instructions/core. Cells: mean (min..max) over seed sets. Delta columns = mean of per-seed relative change of BLISS vs FR-FCFS (WS: higher is better; MS: lower is better). IPC_alone from single-core FR-FCFS runs of the same seed set.
BLISS parameters: blacklist_threshold 4, clear_interval 10000 (fixed by the project spec, not tuned).

| mix | WS FR-FCFS | WS BLISS | dWS | MS FR-FCFS | MS BLISS | dMS | row-hit F / B | read lat F / B (cyc) |
|---|---|---|---|---|---|---|---|---|
| hog_vs_victims | 1.723 (1.720..1.727) | 1.947 (1.940..1.956) | +13.0% | 2.63 (2.61..2.65) | 2.74 (2.72..2.75) | +4.4% | 0.402 / 0.404 | 209 / 208 |
| all_stream | 1.349 (1.349..1.349) | 1.252 (1.252..1.252) | -7.2% | 2.97 (2.97..2.97) | 3.21 (3.21..3.21) | +7.8% | 0.988 / 0.959 | 157 / 168 |
| all_random | 1.524 (1.523..1.525) | 1.524 (1.523..1.525) | +0.0% | 2.63 (2.63..2.63) | 2.63 (2.63..2.64) | +0.1% | 0.000 / 0.000 | 244 / 243 |
| write_heavy | 1.679 (1.668..1.688) | 1.882 (1.866..1.894) | +12.1% | 3.73 (3.72..3.76) | 3.88 (3.88..3.89) | +4.0% | 0.632 / 0.632 | 281 / 281 |
| balanced | 1.535 (1.533..1.536) | 1.763 (1.762..1.766) | +14.9% | 3.06 (3.05..3.06) | 3.20 (3.20..3.20) | +4.6% | 0.372 / 0.375 | 213 / 213 |
| phase_change | 1.777 (1.776..1.779) | 2.055 (2.053..2.059) | +15.6% | 2.66 (2.63..2.68) | 2.40 (2.39..2.41) | -9.7% | 0.378 / 0.375 | 183 / 181 |
| two_hogs | 1.349 (1.347..1.352) | 1.361 (1.355..1.367) | +0.9% | 3.63 (3.62..3.65) | 3.64 (3.63..3.66) | +0.2% | 0.555 / 0.562 | 234 / 232 |
| light_mix | 1.843 (1.843..1.844) | 2.792 (2.789..2.796) | +51.5% | 2.76 (2.76..2.76) | 2.09 (2.09..2.09) | -24.3% | 0.000 / 0.000 | 181 / 175 |

Geomean-free summary over all 24 (mix, seed) pairs: BLISS has higher WS in 20, lower MS in 7.
Mean WS FR-FCFS 1.597, BLISS 1.822; mean MS FR-FCFS 3.009, BLISS 2.974; mean HS FR-FCFS 0.388, BLISS 0.424.

## Blacklist diagnostics (seed set 0)

Per core: fraction of controller cycles spent blacklisted (in parentheses: number of clear intervals in which this core was the first to be blacklisted).

| mix | core 0 | core 1 | core 2 | core 3 | clears |
|---|---|---|---|---|---|
| hog_vs_victims | stream: 0.98 (130) | random: 0.97 (84) | random: 0.97 (71) | light: 0.00 (0) | 284 |
| all_stream | stream: 0.73 (79) | stream: 0.73 (87) | stream: 0.72 (58) | stream: 0.73 (76) | 368 |
| all_random | random: 0.95 (64) | random: 0.95 (60) | random: 0.95 (68) | random: 0.95 (57) | 248 |
| write_heavy | rwmix: 0.94 (140) | rwmix: 0.95 (151) | random: 0.94 (78) | light: 0.00 (0) | 368 |
| balanced | stream: 0.98 (93) | random: 0.97 (74) | strided: 0.98 (146) | light: 0.00 (0) | 312 |
| phase_change | phased: 0.97 (80) | random: 0.96 (61) | phased: 0.97 (86) | light: 0.00 (0) | 226 |
| two_hogs | stream: 0.95 (133) | rwmix: 0.95 (134) | random: 0.93 (53) | random: 0.94 (57) | 376 |
| light_mix | light: 0.00 (0) | light: 0.00 (0) | random: 0.99 (46) | strided: 0.99 (152) | 197 |
