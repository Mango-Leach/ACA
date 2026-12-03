// BLISS -- simplified Blacklisting memory scheduler (aqos project baseline).
//
// Mechanism (as specified for this project; differences from the paper: docs/simplifications.md):
//   * Streak: the controller remembers which core the last *completed* read came from
//     (completed = its final RD command was issued) and how many consecutive completed reads
//     came from that core.  When the streak reaches `blacklist_threshold` (4), that core is
//     blacklisted.
//   * Every `clear_interval` (10000) controller cycles the whole blacklist is cleared.
//   * Priority among timing-ready requests:
//       non-blacklisted  >  row hit  >  older (earlier arrival)  >  earlier in buffer.
//   * Writes are LLC writebacks with source_id = -1 (not attributable to a core): they are
//     never blacklisted and neither extend nor reset a streak.

#include <vector>

#include <fmt/format.h>

#include "ramulator/base/param.h"
#include "ramulator/controller/controller_base.h"
#include "ramulator/controller/scheduler/i_scheduler.h"
#include "ramulator/frontend/i_frontend.h"

namespace Ramulator {

class BLISSScheduler : public IScheduler, public Implementation {
  RAMULATOR_REGISTER_IMPLEMENTATION(IScheduler, BLISSScheduler, "BLISS")

  ControllerBase* m_ctrl = nullptr;

  int m_threshold;       // consecutive completed reads from one core before blacklisting
  int m_clear_interval;  // controller cycles between blacklist clears

  std::vector<char> m_blacklisted;  // per core
  int m_streak_core = -1;
  int m_streak_len = 0;
  Clk_t m_next_clear = 0;
  Clk_t m_last_cycle = -1;          // per-cycle bookkeeping guard (called several times/cycle)

  // stats
  std::vector<size_t> s_blacklist_events;   // times core k was added to the blacklist
  std::vector<size_t> s_blacklisted_cycles; // cycles core k spent blacklisted
  std::vector<size_t> s_first_blacklisted;  // times core k was the FIRST blacklisted after a clear
  bool m_any_since_clear = false;
  size_t s_clears = 0;

 public:
  void init() override {
    m_ctrl = cast_parent<ControllerBase>();
    RAMULATOR_PARSE_PARAM(m_threshold, int, "blacklist_threshold").default_val(4);
    RAMULATOR_PARSE_PARAM(m_clear_interval, int, "clear_interval").default_val(10000);
    m_next_clear = m_clear_interval;
  }

  void setup(IFrontEnd* frontend, IMemorySystem* memory_system) override {
    const int n = frontend->get_num_cores();
    m_blacklisted.assign(n, 0);
    s_blacklist_events.assign(n, 0);
    s_blacklisted_cycles.assign(n, 0);
    s_first_blacklisted.assign(n, 0);
    for (int k = 0; k < n; k++) {
      m_stats.add(fmt::format("blacklist_events_core_{}", k), s_blacklist_events[k]);
      m_stats.add(fmt::format("blacklisted_cycles_core_{}", k), s_blacklisted_cycles[k]);
      m_stats.add(fmt::format("first_blacklisted_core_{}", k), s_first_blacklisted[k]);
    }
    m_stats.add("blacklist_clears", s_clears);
  }

  ReqBuffer::iterator get_best_request(ReqBuffer& buffer, RequestFilterRef filter) override {
    per_cycle();
    auto best = buffer.end();
    for (auto it = buffer.begin(); it != buffer.end(); ++it) {
      it->command = m_ctrl->get_preq_command(it->final_command, it->addr_vec);
      if (filter && !filter(*it)) continue;
      if (!m_ctrl->check_timing(it->command, it->addr_vec)) continue;
      if (best == buffer.end() || better(*it, *best)) best = it;
    }
    return best;
  }

  void on_issue(const Request& req) override {
    // Only completed reads from a known core form streaks.
    if (req.type_id != Request::Type::Read || req.command != req.final_command) return;
    const int core = req.source_id;
    if (core < 0 || core >= (int)m_blacklisted.size()) return;
    if (core == m_streak_core) {
      m_streak_len++;
    } else {
      m_streak_core = core;
      m_streak_len = 1;
    }
    if (m_streak_len >= m_threshold && !m_blacklisted[core]) {
      m_blacklisted[core] = 1;
      s_blacklist_events[core]++;
      if (!m_any_since_clear) {
        s_first_blacklisted[core]++;
        m_any_since_clear = true;
      }
    }
  }

 private:
  bool is_blacklisted(const Request& r) const {
    return r.source_id >= 0 && r.source_id < (int)m_blacklisted.size() && m_blacklisted[r.source_id];
  }

  // true if a should be served before b
  bool better(const Request& a, const Request& b) const {
    const bool bl_a = is_blacklisted(a), bl_b = is_blacklisted(b);
    if (bl_a != bl_b) return !bl_a;
    const bool hit_a = a.command == a.final_command, hit_b = b.command == b.final_command;
    if (hit_a != hit_b) return hit_a;
    return a.arrive < b.arrive;  // ties keep the earlier-in-buffer request
  }

  // Runs once per controller cycle: blacklist clearing and time-blacklisted accounting.
  void per_cycle() {
    const Clk_t clk = m_ctrl->m_clk;
    if (clk == m_last_cycle) return;
    m_last_cycle = clk;
    if (clk >= m_next_clear) {
      std::fill(m_blacklisted.begin(), m_blacklisted.end(), 0);
      m_any_since_clear = false;
      m_next_clear += m_clear_interval;
      s_clears++;
    }
    for (size_t k = 0; k < m_blacklisted.size(); k++) {
      s_blacklisted_cycles[k] += m_blacklisted[k];
    }
  }
};

}  // namespace Ramulator
