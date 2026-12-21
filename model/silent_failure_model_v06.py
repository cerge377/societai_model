"""
the socieTAI – Silent failure model, version 0.6
=================================================

Builds on version 0.5 (harm from wrong output, tolerated deterioration).
New in version 0.6: institutions DECIDE during the failure, based on what
they believe, not on what is true.

    New response "decide": after detection, the institution keeps the faulty
    system running and checks each day a stop rule. Once the rule says stop,
    it switches the system off (after a decision lag) and keeps it off until
    the repair.

    Stop rule (on perceived numbers): switch off when
        e_t x (1 + perceived harm)  >  status-quo bias x (1 - covered)
    i.e. when the perceived cost of carrying on exceeds the (weighted) cost
    of switching off.

    Three sources of bad decisions:
      1. Misjudged harm: the institution sees only a share of the true harm
         per wrong output. By default this share rises with skills:
             perceived share = base + (1 - base) x fallback capacity
         (comparison case: a fixed share, independent of skills)
      2. Status-quo bias: the visible cost of switching off weighs more than
         the diffuse harm of carrying on (weight >= 1)
      3. Decision lag: days between crossing the threshold and switching off

    The damage is always counted with the TRUE harm. The benchmark is the
    best possible switch-off day in hindsight (true harm, no bias, no lag):
    the day, or "never", that gives the least damage. The cost of misjudgment
    is the extra damage of the biased decision compared with that benchmark,
    so it is never negative.

All other model parts are those of version 0.5, which stays reproducible.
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
VARIANTS = v05.VARIANTS
SIM_DAYS = v05.SIM_DAYS
make_parameters = v05.make_parameters
OUTPUT_FOLDER = HERE.parent / "results" / "v06"


def perceived_harm_share(p, tied=True):
    """Share of the true harm per wrong output that the institution sees."""
    if not tied:
        return p["harm_perception_fixed"]
    base = p["harm_perception_base"]
    return min(1.0, base + (1 - base) * p["fallback_capacity"])


def informed(p):
    """The same institution with full information and no biases."""
    q = dict(p)
    q.update(harm_perception_base=1.0, harm_perception_fixed=1.0,
             status_quo_bias=1.0, decision_lag=0)
    return q


def run_decide(p, tied=True, force_off=None, never=False):
    """Simulate the 'decide' response. Returns the daily table and the day
    the system was switched off (None if never before the repair).
    force_off: switch off on this day regardless of the rule (benchmark);
    never: keep the system until the repair (benchmark)."""
    rows = []
    milk_in_tank, operability = p["start_tank"], 1.0
    a, value = p["ai_share"], p["milk_per_day"] * p["milk_price"]
    h_seen = p["harm_per_error"] * perceived_harm_share(p, tied)
    decided_day, off_day = None, None
    for day in range(SIM_DAYS):
        phase = v05.ai_phase(day, p)
        wrong = 0.0
        if phase == "silent":
            e = v05.error_today(day, p)
            lost, wrong = e, e
            operability = 1 - a * lost
        elif phase == "detected":
            days_since = day - p["detection_day"]
            staff, switched = v05.staff_and_switching(days_since, p, p["switch_share"])
            e = v05.error_today(day, p)
            if force_off is not None or never:
                if off_day is None and force_off is not None and day >= force_off:
                    off_day = day
            elif off_day is None and decided_day is None:
                # stop rule on perceived numbers; 'covered' = what people and
                # (once available) other systems can do at full speed
                switch_now = p["switch_share"] if days_since >= p["switch_time"] else 0
                covered = min(1.0, p["fallback_capacity"] + switch_now)
                if e * (1 + h_seen) > p["status_quo_bias"] * (1 - covered):
                    decided_day = day
            if (force_off is None and not never and decided_day is not None
                    and off_day is None and day >= decided_day + p["decision_lag"]):
                off_day = day
            if off_day is not None:
                lost, wrong = max(0.0, 1 - staff - switched), 0.0
            else:
                lost, wrong = e, e
            operability = 1 - a * lost
        else:                                       # repaired: recovery
            operability = operability + p["recovery_speed"] * (1 - operability)
        collected, stored, discarded = v05.farm_day(milk_in_tank, operability, phase, p)
        milk_in_tank = stored
        harm = p["harm_per_error"] * a * wrong * value          # TRUE harm
        rows.append({"day": day, "ai_phase": phase, "dairy_operability": operability,
                     "wrong_share": a * wrong, "milk_discarded_kg": discarded,
                     "milk_collected_kg": collected, "milk_stored_kg": stored,
                     "lost_output_eur": discarded * p["milk_price"], "harm_eur": harm,
                     "damage_eur": discarded * p["milk_price"] + harm,
                     "switched_off": off_day is not None and phase == "detected"})
    return pd.DataFrame(rows), off_day


def best_stop(p):
    """Best possible switch-off day in hindsight: try every day from detection
    to the repair, and 'never'; return (least damage, day or None)."""
    start = int(p["detection_day"])
    end = int(p["detection_day"] + p["repair_duration"])
    best = (run_decide(p, never=True)[0]["damage_eur"].sum(), None)
    for d in range(start, end):
        dmg = run_decide(p, force_off=d)[0]["damage_eur"].sum()
        if dmg < best[0] - 1e-9:
            best = (dmg, d)
    return best


def decide_outcome(p, tied=True):
    """Damage and switch-off day of the biased decision, compared with the
    best possible switch-off day in hindsight."""
    t_b, off_b = run_decide(p, tied)
    d_best, off_best = best_stop(p)
    end = p["detection_day"] + p["repair_duration"]
    d_b = t_b["damage_eur"].sum()
    return {
        "damage_biased": d_b,
        "damage_best": d_best,
        "cost_of_misjudgment": max(0.0, d_b - d_best),
        "off_day_biased": off_b,
        "off_day_best": off_best,
        # days the faulty system ran longer (+) or shorter (-) than best
        "days_kept_too_long": (off_b if off_b is not None else end) - (off_best if off_best is not None else end),
    }
