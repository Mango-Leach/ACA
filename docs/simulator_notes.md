# Simulator notes (Ramulator 2.1)

Pinned version: https://github.com/CMU-SAFARI/ramulator2 commit
`7bead6cb7c4b03e095c6d4769ae3181a8e0bf6da` (2026-11-04, "Visualizer improvements"),
pyproject version 2.1.0. All statements below were checked in that source.

## Environment (Phase 0)
- Host: Windows 11, the build runs in WSL2 Ubuntu 24.04 (16 vCPU, ~7 GB RAM).
  Windows-native MinGW GCC 6.3 cannot compile C++20, so Windows is not used for building.
- Compiler: g++ 13.3.0 (Ubuntu). Python 3.12.3 (system; has PyYAML 6.0.1, which the
  `ramulator` package needs).
- CMake 4.5.1 + Ninja 1.13.2 installed *only* into the project venv `~/aqos/.venv`
  (`python3 -m venv --without-pip .venv && pip3 --python .venv/bin/python install cmake ninja`),
  because no system CMake exists, `python3-venv`/ensurepip is not installed, and sudo is not
  available. Nothing was installed system-wide.
- Configure: `cmake -S . -B build -G Ninja -DCMAKE_BUILD_TYPE=Release -DPython_EXECUTABLE=/usr/bin/python3`
  (pinning the system python so codegen and the nanobind module use the interpreter with PyYAML).

## How the pieces work (as read in source)
1. **Scheduler** (`controller/scheduler/i_scheduler.h`): one method
   `get_best_request(ReqBuffer&, RequestFilterRef)`. Contract: set `req.command =
   get_preq_command(final_command, addr_vec)` *before* calling the filter; filter is
   eligibility-only. `FRFCFS` (`impl/frfcfs.cpp`): ready-before-not-ready, then oldest `arrive`.
2. **Controller tick** (`impl/generic_ddr_controller.cpp` + `controller_base.cpp`):
   `tick_prologue` (clk++, queue-length stats, retire finished reads from `m_pending`) ->
   `m_refresh->tick()` -> rowpolicy/plugin `pre_schedule` -> pick from **active buffer**
   (scheduler, no filter) -> else **priority buffer** (head only, *no scheduler call*) -> else
   **read or write buffer** via `pick_rw_if` (scheduler, filter) -> row-policy upgrade -> issue
   -> rowpolicy/plugin `on_issue` -> retire if `command == final_command`, else move to the active
   buffer if the command is opening (ACT) -> `post_schedule`.
3. **Active buffer**: after its ACT issues, a request moves from the read/write buffer to
   `m_active_buffer`, which is served *first* every cycle. So the scheduler is called up to
   twice per cycle (active buffer, then read/write buffer), and it ranks the active buffer too.
4. **Filter in pick_rw_if** excludes (a) banks targeted by any pending priority request
   ("reserved banks", e.g. the whole rank for a pending REFab) and (b) commands that would
   close a bank another active request still needs (`would_close_active`).
5. **Write mode** (`set_write_mode`, called only inside `pick_rw_if`): enter when
   `write_buffer.size() > high*cap` or the read buffer is empty; leave when
   `write_buffer.size() < low*cap` and reads exist. Watermarks/`m_is_write_mode` are protected.
6. **Read latency** = `depart - arrive` in controller cycles, where `depart = issue_clk +
   spec read_latency`. Only the sum and average are exported: there is no histogram or tail.
   Write-forwarded reads complete in 1 cycle and are counted in the latency sum.
7. **Refresh** (`refresh/impl/all_bank.cpp`): `tick()` every controller cycle; at
   `clk == k*nREFI` it `priority_send`s one `REFab` Request (type_id -1, `Request::Cmd`) per
   scope node (DDR4 scope = Rank). Optional `scatter_interval` staggers nodes. The interface also
   has `blocks(cmd, addr_vec)` (default false). Its prerequisite (PREab) is resolved in
   `pick_priority_if`.
8. **Stats**: `m_stats.add(name, member)` in `setup_base`; Python `sim.stats` is a nested dict.
   Frontend: `cycles_recorded_core_<i>`, `memory_access_cycles_recorded_core_<i>`,
   `num_expected_insts`, LLC counters. Controller: row hit/miss/conflict (total, per R/W, per
   core for reads), request counts (incl. `num_*_served`, forwarded, coalesced,
   `num_maintenance_reqs[_served]`), queue lengths, `read_latency`, `avg_read_latency`,
   throughput in MB/s.
9. **SimpleO3 frontend**: params `clock_ratio`, `num_expected_insts` (per core),
   `traces`, `ipc`=4, `inst_window_depth`=128, `llc_latency`=47, `llc_capacity_per_core`="2MB",
   `llc_associativity`=8, `llc_num_mshr_per_core`=16. Trace lines have 2 or 3 tokens:
   `bubble load [store]`, parsed with `std::stoll` (so **decimal only**: `stoll("0x...")` returns 0).
10. **Power**: `src/ramulator/power` has only the Ayna model, a controller plugin for **HBM2/3/4
    only**. No DDR4 energy model exists in this version, so energy is out of scope unless a
    model is added.
11. **Validation**: an `IssuedCommandValidationHook` plugin and a `tests/controller_scheduling`
    harness exist (`tests/` uses pytest). Use them for "no timing violations".

## Frontend behaviour that matters for the methodology (found in Phase 1)
- **MSHR starvation artifact.** The SimpleO3 LLC has one shared MSHR pool
  (`llc_num_mshr_per_core * N`, stock 16/core), and cores tick in fixed order 0..N-1. In
  all_stream at 40k insts/core with 16/core, core 3 was starved at the *LLC* (IPCs
  0.162/0.166/0.079/**0.000**; 255M MSHR-unavailable events). With 32/core: IPCs
  0.090/0.083/0.081/0.083, 0 MSHR-unavailable events. We use **32/core** (`common.FRONTEND`) so
  interference happens in the memory controller, which is what we study.
- `llc_read_misses` / `llc_read_access` count **every retried send attempt**, so they are
  inflated when MSHRs are full. Do not use them as metrics.
- The LLC is write-allocate. A store miss becomes a DRAM **read**; DRAM writes are only dirty
  evictions, and they carry **`source_id = -1`** (not attributable to a core). Per-core
  controller stats exist only for reads.
- A trace line retires `bubble+1` instructions (the store does not enter the window).
- `cycles_recorded_core_i` = frontend cycle at which core i retires `num_expected_insts`. Cores
  keep running afterwards, so interference continues until the last core finishes. There is
  **no warm-up/reset hook**, so IPC is measured from cycle 0. That is acceptable here because
  no archetype has LLC reuse (footprints of 12-512 MiB, replayed cyclically, vs an 8 MiB LLC),
  so cold-cache effects are negligible.
- IPC_alone runs use a 2 MiB LLC (1 core), while 4-core runs share 8 MiB. Again irrelevant
  without reuse.
- Clocks: frontend `clock_ratio=8`, memory `clock_ratio=3` (CPU 3.2 GHz : DDR4 controller 1.2 GHz).

## Differences from the kit's "verified facts"
- The **priority buffer is not scheduled through the scheduler**: `pick_priority_if` takes the
  head request. The scheduler is called for the active buffer and the selected read/write buffer.
- An **active buffer** exists and has top priority. It holds requests that have already been
  ACT'd, so most of the scheduling freedom is "which request gets its ACT/PRE next", plus
  row hits served straight from the read/write buffer.
- Pending priority requests block **only the banks they target** (for DDR4 REFab that is the
  whole rank), via the filter. They do not block the whole controller.
- The trace parser uses `std::stoll`, so **hex addresses are not supported**. Write decimal.
- `set_write_mode()` runs only when the active and priority buffers have nothing to issue.
- Power: no DDR4 model (Ayna is HBM-only).
- Everything else in the kit's list matched: build steps, Python config style, stats names,
  `cycles_recorded_core_<i>`, interface signatures, the macros, `RoBaRaCoCh`, and
  `CacheLineInterleave`.
