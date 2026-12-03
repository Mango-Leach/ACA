# BLISS: how our version differs from the paper

Our baseline `BLISS` (src/bliss.cpp) is a **simplified** version of the Blacklisting memory
scheduler (L. Subramanian, D. Lee, V. Seshadri, H. Rastogi, O. Mutlu, "The Blacklisting Memory
Scheduler: Achieving High Performance and Fairness at Low Cost", ICCD 2014).

The mechanism implemented is exactly the one the project specification asked for:
- **Blacklisting.** A core is blacklisted after 4 consecutive completed reads from it.
- **Priority.** Non-blacklisted requests first, then row hits, then the oldest request.
- **Clearing.** The whole blacklist is cleared every 10000 cycles.

The paper's own default parameters are, to our knowledge, also threshold 4 and interval 10000.
We did **not** re-read the paper during this project. Anything below marked *(unverified)*
should be checked against the paper before it is quoted.

## Differences

1. **Unit of "application".** We blacklist per *core* (`source_id`). Each core runs one trace, so
   in our setup this is the same thing as one application.
2. **What "served" means.** A read counts as completed when the controller issues its final
   column command (RD).
   - This is also when the read's latency clock stops in Ramulator.
   - It is not when the data reaches the core: the burst and transfer take a few more cycles.
3. **Writes are ignored.**
   - Writes in our system are LLC dirty evictions with `source_id = -1`, so they cannot be
     charged to a core.
   - They never extend or break a streak, and they are never blacklisted.
   - The paper's simulator may attribute writebacks to applications *(unverified)*.
4. **Read/write switching is not BLISS's job.** Ramulator's GenericDDR controller decides when to
   drain writes, using watermarks low 0.2 and high 0.8. While it drains, BLISS only orders the
   write queue, and blacklisting has no effect there because writes have no core.
5. **Requests that bypass the scheduler.**
   - Ramulator first finishes requests already in the *active* buffer (rows it has opened for
     them). These still go through our scheduler.
   - The *priority* buffer (used for maintenance such as refresh) is served head-first and does
     not go through our scheduler.
6. **Only timing-ready commands are candidates.** We pick among requests whose next command can
   issue this cycle. "Row hit" means the next command is the final RD/WR, i.e. the row is open.
   - This is the same convention as Ramulator's stock FR-FCFS.
   - We do not know how the paper treats requests that are not ready.
7. **Clock domain.** The 10000 cycles are memory-controller cycles: DDR4-2400, tCK 0.833 ns,
   so 8.33 µs. If the paper counts CPU cycles, our interval is longer in wall time *(unverified)*.
8. **One shared streak tracker.** We model one controller (1 channel, 1 rank), so there is one
   "last core served" register. The paper describes the multi-channel case *(details unverified)*.
9. **No hardware-cost model.** We do not model the area or latency of the blacklist logic.
10. **System scale (important for interpreting results).**
    - We run 4 cores on one channel. The paper evaluates much larger systems (many more cores,
      several channels) *(exact configuration unverified)*.
    - With 4 cores, 3 of them memory-intensive, almost every intensive core produces 4
      consecutive completions within a few hundred cycles of each clear (measured below).
11. **Baseline difference.** Our FR-FCFS baseline is Ramulator's stock `FRFCFS`. It is
    oldest-ready-first and has no row-hit preference.
    - So BLISS vs FR-FCFS changes two things at once: the blacklist and the row-hit preference.
    - This matters for `all_stream`, where BLISS's row-hit rate drops from 0.988 to 0.959.

## Measured consequence of difference 10 (not a bug, but it changes what BLISS does here)

Source: docs/tables/stepb_bliss.md, seed set 0.

- **Every heavy core gets blacklisted.** In every mix, every memory-intensive core is blacklisted
  for 0.72–0.99 of all controller cycles. Light cores are never blacklisted.
- **The streaming core goes first.** In `hog_vs_victims`, the streaming core is the first to be
  blacklisted in 130 of 284 intervals, versus 84 and 71 for the two random cores. So the spec's
  sanity check, "the streaming core gets blacklisted", passes.
- **But the random cores are blacklisted too,** 97% of the time. In practice our BLISS therefore
  behaves like "light cores first, then row-hit-first FR-FCFS".
- **A larger threshold isolates the hog.** We ran one diagnostic (`hog_vs_victims`, seed 0;
  results/diag/; not used in any headline number):

  | threshold | blacklisted fraction (stream, rnd, rnd, light) | WS | MS |
  |---|---|---|---|
  | 4 (spec) | 0.98, 0.97, 0.97, 0.00 | 1.947 | 2.72 |
  | 16 | 0.79, 0.00, 0.00, 0.00 | 1.908 | 4.72 (streaming core) |
  | 64 | 0.48, 0.00, 0.00, 0.00 | 1.837 | 3.20 (streaming core) |

  With threshold 16 only the streaming core is blacklisted. That helps the random cores but makes
  the streaming core much slower, so max slowdown gets worse.
- **We keep the spec value 4** for all reported results.
