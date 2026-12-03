// AdaptiveQoS scheduler (aqos project) -- Phase 3: scoring + starvation override.
//
// For the buffer it is given (active, read or write buffer), each cycle:
//   1. resolve every request's next command (get_preq_command) and apply the filter;
//   2. keep only timing-ready requests (the controller rejects non-ready picks anyway);
//   3. starvation override: if the OLDEST ready request is older than age_threshold,
//      return it (it is also the oldest of all over-threshold requests);
//   4. otherwise return the highest score, ties -> older arrival -> earlier in buffer:
//        score = w_rowhit * [row hit: next command is the final RD/WR]
//              + w_bank   * [closed bank: next command is ACT]
//              + w_age    * min(age, age_cap)                (age in controller cycles)
//              + w_bpar   * [bank differs from the last issued RD/WR request's bank]
//              + w_slow   * (slowdown[core] - 1)             (writebacks: source -1 -> term 0)
// In write mode the same score ranks writes (bank-aware drain).
//
// Slowdown estimator (Step C; active only if w_slow != 0 and there is more than one core):
//   * Time is cut into epochs of slow_epoch (50000) controller cycles.  In the first
//     N * slow_window cycles of an epoch, core k owns window [k*W, (k+1)*W): its timing-ready
//     requests are picked before everybody else's (the starvation override still wins).
//   * Per core and per epoch we count, separately for "own window" (alone) and "rest of the
//     epoch" (shared): reads served (final RD issued) and demand cycles (cycles in which the
//     core has at least one read in the read or active buffer; counted once per cycle).
//   * At the end of the epoch: est = (served_alone/demand_alone) / (served_shared/demand_shared),
//     clamped to [1, slow_max], and slowdown[k] = slow_ema * slowdown[k] + (1-slow_ema) * est.
//     A core with no demand in either part keeps its previous value.
//   * slow_windows_only = true (ablation): windows and estimator run, the score term is left out.
//
// Equivalence (checked in Phase 3): w_age > 0 and all other weights 0 picks the oldest
// ready request = stock FRFCFS; adding protect_rowhit = true reproduces FRFCFS-RowHit.

#include <algorithm>
#include <limits>
#include <stdexcept>
#include <vector>

#include "ramulator/base/param.h"
#include "ramulator/controller/controller_base.h"
#include "ramulator/controller/scheduler/i_scheduler.h"
#include "ramulator/frontend/i_frontend.h"

namespace Ramulator {

class AdaptiveQoSScheduler : public IScheduler, public Implementation {
  RAMULATOR_REGISTER_IMPLEMENTATION(IScheduler, AdaptiveQoSScheduler, "AdaptiveQoS")

  ControllerBase* m_ctrl = nullptr;

  // ---- parameters (names become Python keyword arguments) ----
  double m_w_rowhit, m_w_bank, m_w_age, m_w_bpar, m_w_slow;
  int m_age_threshold;   // starvation override threshold (controller cycles)
  int m_age_cap;         // age term saturates here
  bool m_protect_rowhit; // FRFCFS-RowHit rule: never PRE a bank with an older pending hit
  int m_slow_epoch;      // estimator epoch length (controller cycles)
  int m_slow_window;     // per-core priority ("alone") window at the start of each epoch
  double m_slow_ema;     // weight of the old value in the EMA
  double m_slow_max;     // clamp of the per-epoch estimate
  bool m_windows_only;   // ablation: run windows + estimator, but leave the score term out

  // ---- state ----
  int m_last_bank = -1;                // flat bank of the last issued read/write command
  std::vector<double> m_slowdown;      // per-core slowdown estimate (EMA), 1.0 initially

  // slowdown estimator
  bool m_est = false;                  // estimator active (w_slow != 0 and > 1 core)
  int m_ncores = 0;
  Clk_t m_last_cycle = -1;             // per-cycle bookkeeping guard
  Clk_t m_epoch_start = 0;
  int m_prio_core = -1;                // core owning the current alone window, -1 = none
  std::vector<size_t> m_sa, m_da, m_ss, m_ds;  // served/demand, alone/shared (this epoch)
  std::vector<char> m_has_read;        // scratch
  std::vector<char> m_bank_has_hit;    // protect_rowhit bookkeeping (per flat bank)
  std::vector<Clk_t> m_bank_hit_arrive;

  // What the last get_best_request returned, so on_issue can attribute the issue.
  int64_t m_pick_id = -1;
  bool m_pick_was_override = false;

  // ---- stats ----
  size_t s_overrides = 0;          // issues where the override changed the decision
  size_t s_issue_hit = 0;          // issued commands by category (RD/WR requests only)
  size_t s_issue_act = 0;
  size_t s_issue_pre = 0;
  Clk_t s_max_wait = 0;            // max (issue clk - arrive) of a request's final command
  size_t s_wait_over_threshold = 0;
  Clk_t s_max_wait_read = 0;       // same, split by request type
  Clk_t s_max_wait_write = 0;
  size_t s_read_over_threshold = 0;
  size_t s_write_over_threshold = 0;
  // estimator stats (per core); totals are summed over the whole run
  size_t s_est_active = 0;
  size_t s_epochs = 0;
  std::vector<double> s_est_final;     // EMA at the end of the run
  std::vector<double> s_est_mean;      // mean of the EMA over epochs (time-averaged estimate)
  std::vector<double> s_raw_mean;      // mean of the clamped per-epoch estimates
  std::vector<size_t> s_est_updates;   // epochs in which the core's estimate was updated
  std::vector<size_t> s_tot_sa, s_tot_da, s_tot_ss, s_tot_ds;

 public:
  void init() override {
    m_ctrl = cast_parent<ControllerBase>();
    RAMULATOR_PARSE_PARAM(m_w_rowhit, double, "w_rowhit").default_val(4.0);
    RAMULATOR_PARSE_PARAM(m_w_bank, double, "w_bank").default_val(1.0);
    RAMULATOR_PARSE_PARAM(m_w_age, double, "w_age").default_val(0.001);
    RAMULATOR_PARSE_PARAM(m_w_bpar, double, "w_bpar").default_val(0.5);
    RAMULATOR_PARSE_PARAM(m_w_slow, double, "w_slow").default_val(2.0);
    RAMULATOR_PARSE_PARAM(m_age_threshold, int, "age_threshold").default_val(4000);
    RAMULATOR_PARSE_PARAM(m_age_cap, int, "age_cap").default_val(20000);
    RAMULATOR_PARSE_PARAM(m_protect_rowhit, bool, "protect_rowhit").default_val(false);
    RAMULATOR_PARSE_PARAM(m_slow_epoch, int, "slow_epoch").default_val(50000);
    RAMULATOR_PARSE_PARAM(m_slow_window, int, "slow_window").default_val(1000);
    RAMULATOR_PARSE_PARAM(m_slow_ema, double, "slow_ema").default_val(0.5);
    RAMULATOR_PARSE_PARAM(m_slow_max, double, "slow_max").default_val(16.0);
    RAMULATOR_PARSE_PARAM(m_windows_only, bool, "slow_windows_only").default_val(false);

    const size_t nbanks = m_ctrl->m_device.m_bank_nodes.size();
    m_bank_has_hit.assign(nbanks, 0);
    m_bank_hit_arrive.assign(nbanks, 0);
  }

  void setup(IFrontEnd* frontend, IMemorySystem* memory_system) override {
    m_stats.add("starvation_overrides", s_overrides);
    m_stats.add("issued_rowhit_cmds", s_issue_hit);
    m_stats.add("issued_act_cmds", s_issue_act);
    m_stats.add("issued_pre_cmds", s_issue_pre);
    m_stats.add("max_wait_cycles", s_max_wait);
    m_stats.add("final_cmds_over_age_threshold", s_wait_over_threshold);
    m_stats.add("max_wait_cycles_read", s_max_wait_read);
    m_stats.add("max_wait_cycles_write", s_max_wait_write);
    m_stats.add("reads_over_age_threshold", s_read_over_threshold);
    m_stats.add("writes_over_age_threshold", s_write_over_threshold);

    m_ncores = frontend->get_num_cores();
    m_slowdown.assign(m_ncores, 1.0);
    m_est = (m_w_slow != 0.0 || m_windows_only) && (m_ncores > 1);
    if (m_est && (long)m_ncores * m_slow_window > m_slow_epoch) {
      throw std::runtime_error("AdaptiveQoS: num_cores * slow_window must not exceed slow_epoch");
    }
    for (auto* v : {&m_sa, &m_da, &m_ss, &m_ds, &s_est_updates, &s_tot_sa, &s_tot_da, &s_tot_ss, &s_tot_ds}) {
      v->assign(m_ncores, 0);
    }
    m_has_read.assign(m_ncores, 0);
    s_est_final.assign(m_ncores, 1.0);
    s_est_mean.assign(m_ncores, 0.0);
    s_raw_mean.assign(m_ncores, 0.0);
    s_est_active = m_est;
    m_stats.add("slow_estimator_active", s_est_active);
    m_stats.add("slow_epochs", s_epochs);
    m_stats.add("slow_est_final", s_est_final);
    m_stats.add("slow_est_mean", s_est_mean);
    m_stats.add("slow_raw_mean", s_raw_mean);
    m_stats.add("slow_est_updates", s_est_updates);
    m_stats.add("slow_served_alone", s_tot_sa);
    m_stats.add("slow_demand_alone", s_tot_da);
    m_stats.add("slow_served_shared", s_tot_ss);
    m_stats.add("slow_demand_shared", s_tot_ds);
  }

  ReqBuffer::iterator get_best_request(ReqBuffer& buffer, RequestFilterRef filter) override {
    m_pick_id = -1;
    const Clk_t clk = m_ctrl->m_clk;
    if (m_est) per_cycle(clk);  // before the empty check: must run every cycle
    if (buffer.size() == 0) {
      return buffer.end();
    }
    auto& dev = m_ctrl->m_device;

    // Step 1a: resolve commands; with protect_rowhit also record, per bank, the oldest
    // request that is a row hit (exactly FRFCFS-RowHit's first pass, over the whole buffer).
    if (m_protect_rowhit) {
      std::fill(m_bank_has_hit.begin(), m_bank_has_hit.end(), 0);
    }
    for (auto it = buffer.begin(); it != buffer.end(); ++it) {
      it->command = m_ctrl->get_preq_command(it->final_command, it->addr_vec);
      if (m_protect_rowhit && dev.check_rowbuffer_hit(it->final_command, it->addr_vec, clk)) {
        const int b = dev.get_flat_bank_id(it->addr_vec);
        if (!m_bank_has_hit[b] || it->arrive < m_bank_hit_arrive[b]) {
          m_bank_has_hit[b] = 1;
          m_bank_hit_arrive[b] = it->arrive;
        }
      }
    }

    auto best = buffer.end();
    auto oldest = buffer.end();
    double best_score = -std::numeric_limits<double>::infinity();
    bool best_prio = false;  // best belongs to the core owning the current alone window

    for (auto it = buffer.begin(); it != buffer.end(); ++it) {
      // Step 1b: eligibility filter, then the optional row-hit protection.
      if (filter && !filter(*it)) continue;
      if (m_protect_rowhit && would_preempt_rowhit(*it)) continue;
      // Step 2: timing-ready only.
      if (!m_ctrl->check_timing(it->command, it->addr_vec)) continue;

      if (oldest == buffer.end() || it->arrive < oldest->arrive) oldest = it;

      // Step 4: score (the alone-window owner, if any, ranks above everybody).
      const double s = score(*it, clk);
      const bool prio = (m_prio_core >= 0 && it->source_id == m_prio_core);
      if (best == buffer.end() || (prio && !best_prio) ||
          (prio == best_prio && (s > best_score || (s == best_score && it->arrive < best->arrive)))) {
        best = it;
        best_score = s;
        best_prio = prio;
      }
    }

    if (best == buffer.end()) {
      return best;
    }
    // Step 3: starvation override.
    if (clk - oldest->arrive > m_age_threshold) {
      m_pick_id = oldest->id;
      m_pick_was_override = (oldest != best);
      return oldest;
    }
    m_pick_id = best->id;
    m_pick_was_override = false;
    return best;
  }

  void on_issue(const Request& req) override {
    if (req.type_id != Request::Type::Read && req.type_id != Request::Type::Write) {
      return;  // refresh / maintenance commands are not scheduled by us
    }
    const auto& meta = m_ctrl->m_device.m_spec->command_meta[req.command];
    if (meta.is_opening) {
      s_issue_act++;
    } else if (meta.is_closing && req.command != req.final_command) {
      s_issue_pre++;
    } else {
      s_issue_hit++;
    }
    if (req.command == req.final_command) {
      const Clk_t wait = m_ctrl->m_clk - req.arrive;
      s_max_wait = std::max(s_max_wait, wait);
      if (wait > m_age_threshold) s_wait_over_threshold++;
      const bool is_read = (req.type_id == Request::Type::Read);
      Clk_t& mw = is_read ? s_max_wait_read : s_max_wait_write;
      mw = std::max(mw, wait);
      if (wait > m_age_threshold) (is_read ? s_read_over_threshold : s_write_over_threshold)++;
    }
    if (req.id == m_pick_id && m_pick_was_override) {
      s_overrides++;
    }
    if (m_est && req.type_id == Request::Type::Read && req.command == req.final_command &&
        req.source_id >= 0 && req.source_id < m_ncores) {
      (req.source_id == m_prio_core ? m_sa : m_ss)[req.source_id]++;
    }
    m_last_bank = m_ctrl->m_device.get_flat_bank_id(req.addr_vec);
  }

 private:
  // Once per controller cycle: close the epoch if it ended, set the window owner, and count
  // demand cycles (a core has demand if it has a read in the read or active buffer).
  void per_cycle(Clk_t clk) {
    if (clk == m_last_cycle) return;
    m_last_cycle = clk;
    if (clk - m_epoch_start >= m_slow_epoch) {
      end_epoch();
      m_epoch_start += m_slow_epoch;
    }
    const Clk_t pos = clk - m_epoch_start;
    m_prio_core = (pos < (Clk_t)m_ncores * m_slow_window) ? (int)(pos / m_slow_window) : -1;

    std::fill(m_has_read.begin(), m_has_read.end(), 0);
    for (const ReqBuffer* q : {&m_ctrl->read_queue(), &m_ctrl->active_queue()}) {
      for (const auto& r : q->buffer) {
        if (r.type_id == Request::Type::Read && r.source_id >= 0 && r.source_id < m_ncores) {
          m_has_read[r.source_id] = 1;
        }
      }
    }
    for (int k = 0; k < m_ncores; k++) {
      if (m_has_read[k]) (k == m_prio_core ? m_da : m_ds)[k]++;
    }
  }

  void end_epoch() {
    s_epochs++;
    for (int k = 0; k < m_ncores; k++) {
      s_tot_sa[k] += m_sa[k]; s_tot_da[k] += m_da[k];
      s_tot_ss[k] += m_ss[k]; s_tot_ds[k] += m_ds[k];
      if (m_da[k] > 0 && m_ds[k] > 0) {
        const double rate_alone = (double)m_sa[k] / m_da[k];
        const double rate_shared = (double)m_ss[k] / m_ds[k];
        double est = rate_shared > 0 ? rate_alone / rate_shared : m_slow_max;
        est = std::min(std::max(est, 1.0), m_slow_max);
        m_slowdown[k] = m_slow_ema * m_slowdown[k] + (1.0 - m_slow_ema) * est;
        s_est_updates[k]++;
        s_raw_mean[k] += (est - s_raw_mean[k]) / s_est_updates[k];
      }
      s_est_mean[k] += (m_slowdown[k] - s_est_mean[k]) / s_epochs;
      s_est_final[k] = m_slowdown[k];
      m_sa[k] = m_da[k] = m_ss[k] = m_ds[k] = 0;
    }
  }

  double score(const Request& req, Clk_t clk) const {
    const auto& meta = m_ctrl->m_device.m_spec->command_meta[req.command];
    const bool row_hit = (req.command == req.final_command);
    const bool closed_bank = meta.is_opening;
    const Clk_t age = std::min<Clk_t>(clk - req.arrive, m_age_cap);
    const bool other_bank = m_ctrl->m_device.get_flat_bank_id(req.addr_vec) != m_last_bank;
    const double sd = (!m_windows_only && req.source_id >= 0 && req.source_id < (int)m_slowdown.size())
                          ? m_slowdown[req.source_id] : 1.0;  // writebacks have source -1
    return m_w_rowhit * row_hit + m_w_bank * closed_bank + m_w_age * static_cast<double>(age) +
           m_w_bpar * other_bank + m_w_slow * (sd - 1.0);
  }

  // Same rule as FRFCFS-RowHit::would_preempt_rowhit.
  bool would_preempt_rowhit(const Request& req) const {
    const auto& spec = *m_ctrl->m_device.m_spec;
    if (!spec.command_meta[req.command].is_closing) return false;
    if (req.command == req.final_command) return false;
    if (spec.bank_targets[req.command] != BankTarget::Single) return false;
    const int b = m_ctrl->m_device.get_flat_bank_id(req.addr_vec);
    return m_bank_has_hit[b] && m_bank_hit_arrive[b] <= req.arrive;
  }
};

}  // namespace Ramulator
