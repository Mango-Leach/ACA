# Phase 3 equivalence (N = 1,000,000 insts/core)

## Exact checks (identical frontend + controller stats)

| mix | (a) patch neutral FRFCFS | (b) patch neutral RowHit | (c) aqos_eq = FRFCFS | (d) aqos_eq_rowhit = RowHit |
|---|---|---|---|---|
| hog_vs_victims | identical | identical | identical | identical |
| all_stream | identical | identical | identical | identical |
| all_random | identical | identical | identical | identical |
| write_heavy | identical | identical | identical | identical |
| balanced | identical | identical | identical | identical |
| phase_change | identical | identical | identical | identical |
| two_hogs | identical | identical | identical | identical |
| light_mix | identical | identical | identical | identical |

## Side by side

WS = weighted speedup, MS = max slowdown, hit = row-hit rate, lat = avg read latency (controller cycles), maxwait = longest request wait (scheduler counter).

| mix | frfcfs | aqos_eq | frfcfs_rowhit | aqos_eq_rowhit | aqos_rowfirst | aqos |
|---|---|---|---|---|---|---|
| hog_vs_victims | WS 1.724 / MS 2.62 / hit 0.401 / lat 209 | WS 1.724 / MS 2.62 / hit 0.401 / lat 209 / mw 1474 | WS 1.879 / MS 2.34 / hit 0.424 / lat 198 | WS 1.879 / MS 2.34 / hit 0.424 / lat 198 / mw 1362 | WS 1.731 / MS 2.78 / hit 0.450 / lat 203 / mw 1610 | WS 1.740 / MS 2.77 / hit 0.457 / lat 202 / mw 1488 |
| all_stream | WS 1.349 / MS 2.97 / hit 0.988 / lat 157 | WS 1.349 / MS 2.97 / hit 0.988 / lat 157 / mw 910 | WS 1.343 / MS 2.98 / hit 0.988 / lat 157 | WS 1.343 / MS 2.98 / hit 0.988 / lat 157 / mw 828 | WS 1.345 / MS 2.98 / hit 0.986 / lat 157 / mw 907 | WS 1.349 / MS 2.98 / hit 0.988 / lat 157 / mw 946 |
| all_random | WS 1.525 / MS 2.63 / hit 0.000 / lat 244 | WS 1.525 / MS 2.63 / hit 0.000 / lat 244 / mw 1042 | WS 1.525 / MS 2.63 / hit 0.000 / lat 244 | WS 1.525 / MS 2.63 / hit 0.000 / lat 244 / mw 1042 | WS 1.525 / MS 2.62 / hit 0.000 / lat 244 / mw 1025 | WS 1.525 / MS 2.63 / hit 0.000 / lat 244 / mw 1109 |
| write_heavy | WS 1.680 / MS 3.72 / hit 0.632 / lat 282 | WS 1.680 / MS 3.72 / hit 0.632 / lat 282 / mw 175815 | WS 1.738 / MS 3.29 / hit 0.651 / lat 268 | WS 1.738 / MS 3.29 / hit 0.651 / lat 268 / mw 149233 | WS 1.679 / MS 3.84 / hit 0.641 / lat 281 / mw 163278 | WS 1.681 / MS 3.86 / hit 0.638 / lat 283 / mw 180711 |
| balanced | WS 1.536 / MS 3.06 / hit 0.370 / lat 213 | WS 1.536 / MS 3.06 / hit 0.370 / lat 213 / mw 1484 | WS 1.639 / MS 2.62 / hit 0.374 / lat 204 | WS 1.639 / MS 2.62 / hit 0.374 / lat 204 / mw 1406 | WS 1.556 / MS 3.26 / hit 0.435 / lat 205 / mw 1550 | WS 1.546 / MS 3.23 / hit 0.430 / lat 206 / mw 1503 |
| phase_change | WS 1.776 / MS 2.68 / hit 0.377 / lat 183 | WS 1.776 / MS 2.68 / hit 0.377 / lat 183 / mw 1450 | WS 1.807 / MS 2.68 / hit 0.368 / lat 181 | WS 1.807 / MS 2.68 / hit 0.368 / lat 181 / mw 1470 | WS 1.782 / MS 2.68 / hit 0.389 / lat 182 / mw 1265 | WS 1.785 / MS 2.62 / hit 0.387 / lat 182 / mw 1398 |
| two_hogs | WS 1.349 / MS 3.65 / hit 0.555 / lat 234 | WS 1.349 / MS 3.65 / hit 0.555 / lat 234 / mw 178798 | WS 1.422 / MS 3.24 / hit 0.578 / lat 224 | WS 1.422 / MS 3.24 / hit 0.578 / lat 224 / mw 156767 | WS 1.363 / MS 3.65 / hit 0.563 / lat 231 / mw 120227 | WS 1.365 / MS 3.69 / hit 0.566 / lat 232 / mw 159391 |
| light_mix | WS 1.844 / MS 2.76 / hit 0.000 / lat 181 | WS 1.844 / MS 2.76 / hit 0.000 / lat 181 / mw 826 | WS 1.844 / MS 2.76 / hit 0.000 / lat 181 | WS 1.844 / MS 2.76 / hit 0.000 / lat 181 / mw 826 | WS 1.844 / MS 2.76 / hit 0.000 / lat 181 / mw 826 | WS 1.845 / MS 2.76 / hit 0.000 / lat 181 / mw 847 |

## Starvation bound (aqos defaults, age_threshold = 4000)

Waits are arrive -> final command, in controller cycles. Writes are posted (cores do not stall on them) and are only scheduled in write mode, so their waits are bounded by the watermark policy, not by the override.

| mix | overrides | read max wait | reads over thr | write max wait | writes over thr |
|---|---|---|---|---|---|
| hog_vs_victims | 0 | 1488 | 0 | 0 | 0 |
| all_stream | 0 | 946 | 0 | 0 | 0 |
| all_random | 0 | 1109 | 0 | 0 | 0 |
| write_heavy | 1 | 2393 | 0 | 180711 | 163 |
| balanced | 0 | 1503 | 0 | 0 | 0 |
| phase_change | 0 | 1398 | 0 | 0 | 0 |
| two_hogs | 7 | 1804 | 0 | 159391 | 302 |
| light_mix | 0 | 847 | 0 | 0 | 0 |

**Exact-check failures:** none
