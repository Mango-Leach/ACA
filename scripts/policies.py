"""Policy registry: maps a policy name (+ parameter overrides) to Ramulator components.

build(policy, params) returns (scheduler, refresh_manager, GenericDDR kwargs).
params may contain controller keys (CTRL_DEFAULTS) and scheduler parameters; any other
key is an error, so a typo can never silently fall back to a default.
"""

import ramulator as R
from ramulator.param import Param

CTRL_DEFAULTS = dict(wr_low_watermark=0.2, wr_high_watermark=0.8,
                     read_buffer_size=32, write_buffer_size=32)

# AdaptiveQoS presets.  "eq" = all weights 0 except age -> oldest-ready = stock FRFCFS.
_ZERO = dict(w_rowhit=0.0, w_bank=0.0, w_bpar=0.0, w_slow=0.0, w_age=0.001)
AQOS_PRESETS = {
    # scoring only (spec default weights, slowdown term off).  Identical to every earlier
    # "aqos" run: before Step C the slowdown estimate was fixed at 1, so the term was 0.
    "aqos": dict(w_slow=0.0),
    "aqos_slow": {},                                           # + slowdown term (w_slow 2.0)
    # ablation: priority windows (and estimator) on, slowdown score term off
    "aqos_win": dict(slow_windows_only=True),
    "aqos_eq": dict(_ZERO),                                    # must equal frfcfs exactly
    "aqos_eq_rowhit": dict(_ZERO, protect_rowhit=True),        # must equal frfcfs_rowhit exactly
    # the spec's sanity config: huge row-hit weight + age, no override -> row-hit-first FR-FCFS
    "aqos_rowfirst": dict(_ZERO, w_rowhit=1e6, age_threshold=2**30),
}


def _param_names(cls):
    return {k for k, v in vars(cls).items() if isinstance(v, Param)}


def build(policy: str, params: dict):
    params = dict(params)
    ctrl_kwargs = dict(CTRL_DEFAULTS)
    for k in list(params):
        if k in CTRL_DEFAULTS:
            ctrl_kwargs[k] = params.pop(k)

    if policy == "frfcfs":
        sched = R.scheduler.FRFCFS()
    elif policy == "frfcfs_rowhit":
        sched = R.scheduler.FRFCFSRowHit()
    elif policy in AQOS_PRESETS:
        cfg = dict(AQOS_PRESETS[policy])
        cfg.update(params)
        params = {}
        unknown = set(cfg) - _param_names(R.scheduler.AdaptiveQoS)
        if unknown:
            raise KeyError(f"unknown AdaptiveQoS parameter(s): {sorted(unknown)}")
        sched = R.scheduler.AdaptiveQoS(**cfg)
    elif policy == "bliss":
        cfg, params = dict(params), {}
        unknown = set(cfg) - _param_names(R.scheduler.BLISS)
        if unknown:
            raise KeyError(f"unknown BLISS parameter(s): {sorted(unknown)}")
        sched = R.scheduler.BLISS(**cfg)
    else:
        raise KeyError(f"unknown policy {policy!r}")
    if params:
        raise KeyError(f"parameter(s) {sorted(params)} not used by policy {policy!r}")
    return sched, R.refresh_manager.AllBank(), ctrl_kwargs


def resolved_params(policy: str, params: dict) -> dict:
    """The full scheduler parameter set a run used (for the result JSON)."""
    if policy in AQOS_PRESETS:
        cls = R.scheduler.AdaptiveQoS
        full = {k: vars(cls)[k].default for k in _param_names(cls)}
        full.update(AQOS_PRESETS[policy])
        full.update({k: v for k, v in params.items() if k not in CTRL_DEFAULTS})
        return full
    if policy == "bliss":
        cls = R.scheduler.BLISS
        full = {k: vars(cls)[k].default for k in _param_names(cls)}
        full.update({k: v for k, v in params.items() if k not in CTRL_DEFAULTS})
        return full
    return {}
