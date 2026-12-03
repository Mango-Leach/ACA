# Design notes

## Simulator modifications (patches/0001-scheduler-hooks.patch, 21 added lines, 0 removed)
Generated with `git diff` on exactly these four files (never the codegen-rewritten
`dram/impl/*.cpp` or generated Python wrappers):

| file | change | why |
|---|---|---|
| `controller/scheduler/i_scheduler.h` | `virtual void on_issue(const Request&) {}` | the scheduler learns what was issued (last bank, wait times, later epoch counters); no-op default keeps stock schedulers unchanged |
| `controller/impl/generic_ddr_controller.cpp` | `m_scheduler->on_issue(*cand.it);` after the plugins' `on_issue` | calls the hook |
| `controller/controller_base.h` | public `set_write_watermarks`, `is_write_mode`, `num_cores`, `read_queue`, `write_queue`, `active_queue`, `priority_queue_size` | watermarks and buffers are protected members; tuners (Phase 4) and the slowdown estimator (Phase 5) need them |
| `controller/CMakeLists.txt` | glob `controller/aqos/*.{cpp,h}` into the controller target | our components are compiled without listing them one by one |

`scripts/setup_sim.sh` applies the patches (idempotently), copies `src/*` into
`ramulator2/src/ramulator/controller/aqos/` (a copy rather than a symlink, because codegen's
`os.walk` does not follow symlinks), and builds. The patch is behaviour-neutral: stock FRFCFS
and FRFCFS-RowHit give stats identical to the unpatched build (Phase 3, checks a and b).

## AdaptiveQoS scheduler (src/adaptive_qos.cpp)
Called by the controller for the **active buffer** (requests already ACT'd) and then for the
**read or write buffer** (write mode decides which). For the buffer it is given:
1. resolve each request's next command and apply the controller's filter;
2. keep only timing-ready requests;
3. **starvation override**: if the oldest ready request is older than `age_threshold`,
   pick it;
4. else pick the max of
   `w_rowhit*[hit] + w_bank*[closed bank] + w_age*min(age, age_cap) + w_bpar*[bank != last] + w_slow*(slowdown-1)`,
   breaking ties by older arrival, then by buffer order.

The category comes from the resolved command: final RD/WR = row hit, ACT = closed bank,
PRE = conflict. So with `w_rowhit > w_bank > 0` the order is hit > closed bank > conflict.
In write mode the same score ranks writes (bank-aware drain).

| parameter | default | meaning |
|---|---|---|
| w_rowhit | 4.0 | row-hit bonus |
| w_bank | 1.0 | closed-bank (ACT-only) bonus |
| w_age | 0.001 /cycle | age term |
| w_bpar | 0.5 | bonus for a bank other than the last issued one |
| w_slow | 2.0 | fairness weight on (slowdown - 1); slowdown = 1 until Phase 5 |
| age_threshold | 4000 cycles | starvation override |
| age_cap | 20000 cycles | age term saturation |
| protect_rowhit | false | FRFCFS-RowHit's rule: never PRE a bank that has an older pending row hit |

`protect_rowhit` is an addition to the spec. It exists so that FRFCFS-RowHit can be
reproduced exactly, and it is off by default.

### Why the equivalence configurations are what they are
Ramulator's stock `FRFCFS` is "oldest timing-ready first" and does **not** prefer row hits
(that is `FRFCFS-RowHit`, which additionally forbids a PRE that would destroy an older
pending hit). Therefore:
- `aqos_eq` (only `w_age > 0`) is exactly oldest-ready, so it must equal FRFCFS **bit for bit**.
  The override also picks the oldest, so it cannot change anything.
- `aqos_eq_rowhit` (`aqos_eq` + `protect_rowhit`) must equal FRFCFS-RowHit bit for bit.
- The spec's sanity config (`aqos_rowfirst`: `w_rowhit = 1e6`, age, no override) is
  *row-hit-first* FR-FCFS (Rixner et al.). This is the classic textbook policy but **not** the
  same as either stock scheduler, so it is compared, not required to match.

### Scheduler counters (stats under memory_system.controller.scheduler)
`starvation_overrides` (issues where the override changed the pick), `issued_{rowhit,act,pre}_cmds`,
`max_wait_cycles[_read|_write]` (longest arrive-to-final-command wait),
`{reads,writes}_over_age_threshold`.

### What the starvation override does and does not bound
It bounds waits only for requests in the buffer the controller asks about. In read mode the
write buffer is never offered to the scheduler, so a write waits until the buffer crosses the
high watermark (or reads run out). Measured in Phase 3: read waits stay at or below 2.4k cycles
(0 over the threshold) in every mix, but in write_heavy and two_hogs writes wait up to
~180k cycles, **under stock FRFCFS too**. Writes are posted, so cores do not stall on them, and
reads to a buffered address are forwarded. Validation check 5 is therefore stated for reads,
and long write residency is a watermark-policy property (tuned by the Phase 4 arms).
