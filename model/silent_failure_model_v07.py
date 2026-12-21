"""
the socieTAI – Silent failure model, version 0.7
=================================================

Builds on version 0.6 (decisions under misjudgment). New in version 0.7:

    1. STOP RULES SET IN ADVANCE. Before any failure, the institution agrees
       a trigger: switch the system off once the observed share of wrong
       output exceeds
           trigger = (1 - min(1, f + s)) / (1 + planning-time harm estimate)
       (the one-day threshold from v0.5, computed with what the institution
       believes at planning time). Once triggered, the rule switches the
       system off after an implementation lag (0-1 days). A rule removes the
       status-quo bias (nobody has to decide to stop) and the deliberation
       lag, but not a wrong harm estimate made at planning time.

    2. OBSERVED ERRORS. Both the rule and case-by-case decisions now act on
       the OBSERVED share of wrong output, not the true one. The share that is
       noticed rises with skills:
           noticed share = base + (1 - base) x fallback capacity
       (comparison case: a fixed share, independent of skills). Damage is
       always counted with the true error and the true harm.

    Three ways of deciding after detection are compared:
      (a) case by case, as in v0.6 (misjudged harm, status-quo bias,
          decision lag), now on observed errors
      (b) a stop rule set in advance
      (c) the best switch-off day in hindsight (benchmark)
    plus a rule CALIBRATED to observation: the trigger is lowered by the share
    of wrong output the institution expects to notice (a rule set on what can
    actually be measured).

With error_observation_base = 1 (everything noticed), case-by-case decisions
reproduce version 0.6.
"""

import importlib.util
from pathlib import Path

import numpy as np
import pandas as pd

HERE = Path(__file__).parent
_spec = importlib.util.spec_from_file_location("v05", HERE / "silent_failure_model_v05.py")
v05 = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(v05)

BASE = v05.BASE
INPUTS = v05.INPUTS
SIM_DAYS = v05.SIM_DAYS
make_parameters = v05.make_parameters
OUTPUT_FOLDER = HERE.parent / "results" / "v07"


def share_seen(p, base_key, fixed_key, tied=True):
    """Share of something (harm, wrong output) the institution notices."""
    if not tied:
        return p[fixed_key]
    base = p[base_key]
    return min(1.0, base + (1 - base) * p["fallback_capacity"])


def rule_trigger(p):
    """Error level at which the rule set in advance switches the system off."""
    covered = min(1.0, p["fallback_capacity"] + p["switch_share"])
    h_plan = p["harm_per_error"] * p["planning_harm_factor"]
    return (1 - covered) / (1 + h_plan)


def simulate(p, method="case", tied=True, force_off=None):
    """One run after a silent failure.

    method: "case"  = case-by-case decision on observed errors (v0.6 logic)
            "rule"  = stop rule set in advance, on observed errors
            "force" = switch off on day force_off (benchmark search)
            "never" = keep the system until the repair (benchmark search)
    tied:   whether noticing harm and errors rises with skills
    Returns (total damage in EUR, switch-off day or None)."""
    milk_in_tank, operability = p["start_tank"], 1.0
    a, value = p["ai_share"], p["milk_per_day"] * p["milk_price"]
    h_seen = p["harm_per_error"] * share_seen(p, "harm_perception_base", "harm_perception_fixed", tied)
    noticed = share_seen(p, "error_observation_base", "error_observation_fixed", tied)
    trigger = rule_trigger(p)
    if p.get("rule_calibrated"):
        # the institution knows it notices only part of the wrong output
        # (its planning-time estimate of that share) and lowers the trigger
        trigger *= noticed
    decided, off_day, total = None, None, 0.0
    for day in range(SIM_DAYS):
        phase = v05.ai_phase(day, p)
        wrong = 0.0
        if phase == "silent":
            e = v05.error_today(day, p)
            operability = 1 - a * e
            wrong = e
        elif phase == "detected":
            days_since = day - p["detection_day"]
            staff, switched = v05.staff_and_switching(days_since, p, p["switch_share"])
            e = v05.error_today(day, p)
            e_obs = e * noticed
            if off_day is None:
                if method == "force" and day >= force_off:
                    off_day = day
                elif method == "rule":
                    if decided is None and e_obs > trigger:
                        decided = day
                    if decided is not None and day >= decided + p["rule_lag"]:
                        off_day = day
                elif method == "case":
                    if decided is None:
                        switch_now = p["switch_share"] if days_since >= p["switch_time"] else 0
                        covered = min(1.0, p["fallback_capacity"] + switch_now)
                        if e_obs * (1 + h_seen) > p["status_quo_bias"] * (1 - covered):
                            decided = day
                    if decided is not None and day >= decided + p["decision_lag"]:
                        off_day = day
            if off_day is not None:
                operability = 1 - a * max(0.0, 1 - staff - switched)
            else:
                operability = 1 - a * e
                wrong = e
        else:
            operability = operability + p["recovery_speed"] * (1 - operability)
        _, milk_in_tank, discarded = v05.farm_day(milk_in_tank, operability, phase, p)
        total += discarded * p["milk_price"] + p["harm_per_error"] * a * wrong * value
    return total, off_day


def best_decision(p):
    """Best switch-off day in hindsight (true values): (damage, day or None)."""
    best = (simulate(p, "never")[0], None)
    start, end = int(p["detection_day"]), int(p["detection_day"] + p["repair_duration"])
    for d in range(start, end):
        dmg = simulate(p, "force", force_off=d)[0]
        if dmg < best[0] - 1e-9:
            best = (dmg, d)
    return best


def compare(p, tied=True, factors=(0.5, 2.0)):
    """Damage of each way of deciding, and its extra damage over the best.
    factors: planning-time harm misestimates to test (rule set too lax with
    factor < 1, too strict with factor > 1)."""
    d_best, off_best = best_decision(p)
    out = {"best": {"damage": d_best, "off_day": off_best, "extra": 0.0}}
    d, off = simulate(p, "case", tied)
    out["case_by_case"] = {"damage": d, "off_day": off, "extra": d - d_best}
    d, off = simulate(p, "rule", tied)
    out["rule"] = {"damage": d, "off_day": off, "extra": d - d_best}
    q = dict(p); q["rule_calibrated"] = True
    d, off = simulate(q, "rule", tied)
    out["rule_calibrated"] = {"damage": d, "off_day": off, "extra": d - d_best}
    for f in factors:
        q = dict(p); q["planning_harm_factor"] = p["planning_harm_factor"] * f
        d, off = simulate(q, "rule", tied)
        out[f"rule_harm_x{f:g}"] = {"damage": d, "off_day": off, "extra": d - d_best}
    return out
