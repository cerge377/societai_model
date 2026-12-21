"""
the socieTAI – Silent failure model, version 0.5
=================================================

Builds on version 0.4 (three responses after detection, growing errors,
deliberate cut-off). New in version 0.5:

    1. HARM FROM WRONG OUTPUT. Until v0.4 the model counted only lost output.
       Now every unit of work the faulty AI system gets wrong also causes
       extra harm: harm_per_error times the value of that work (e.g. spoiled
       loads, broken cold chains, wasted truck runs; high values stand for
       serious or irreversible harm). Switching the system off causes no such
       harm; keeping it does. harm_per_error = 0 reproduces version 0.4.

    2. TOLERATED DETERIORATION as an error level: the share of wrong output
       at which switching off becomes cheaper than keeping the system.
       Computed two ways:
         - analytically, for one day once manual work is up to speed:
               e* = (1 - covered) / (1 + h)
           (covered = what people and other systems can do; h = harm per error)
         - by simulation, over a whole failure including buffers and ramp-up

Damage = value of lost output (milk that has to be discarded) + harm from
wrong output. Both in EUR per farm.

This file holds the model itself. The analyses are in analyses_v05.py,
the robustness check in robustness_v05.py, the dashboard export in
export_dashboard_v05.py.

All values are PLACEHOLDERS.
"""

from pathlib import Path

import numpy as np
import pandas as pd


# =============================================================================
# STEP 1: INPUTS (as in v0.4)
# =============================================================================

SIM_DAYS = 90
MODEL_FOLDER = Path(__file__).parent
INPUT_FOLDER = MODEL_FOLDER.parent / "inputs"
OUTPUT_FOLDER = MODEL_FOLDER.parent / "results" / "v05"
COUNTRY_FILE = "inputs_germany.csv"
SCENARIO_FILE = "scenario.csv"


def load_inputs():
    country = pd.read_csv(INPUT_FOLDER / COUNTRY_FILE, sep=";")
    scenario = pd.read_csv(INPUT_FOLDER / SCENARIO_FILE, sep=";")
    return pd.concat([country, scenario], ignore_index=True).set_index("parameter")


INPUTS = load_inputs()
BASE = INPUTS["value"].to_dict()

VARIANTS = {
    "Main scenario":       {"providers": "few",  "skills": "eroded"},
    "Diverse providers":   {"providers": "many", "skills": "eroded"},
    "Practiced fallbacks": {"providers": "few",  "skills": "intact"},
    "Reference":           {"providers": "many", "skills": "intact"},
}


def make_parameters(providers, skills, base=None):
    p = dict(BASE if base is None else base)
    if skills == "intact":
        p["fallback_capacity"] = p["fallback_capacity_intact"]
        p["detection_day"] = p["detection_day_intact"]
    if providers == "many":
        p["switch_share"] = p["switch_share_many"]
        p["switch_time"] = p["switch_time_many"]
    p["tank_capacity"] = p["tank_days"] * p["milk_per_day"]
    p["start_tank"] = min(p["start_tank_days"], p["tank_days"]) * p["milk_per_day"]
    return p


# =============================================================================
# STEP 2: MODULE 1 – THE TRIGGER (as in v0.4)
# =============================================================================

def ai_phase(day, p, trigger="failure"):
    if trigger == "cutoff":
        return "cut" if day < p["cutoff_duration"] else "fixed"
    if day < p["detection_day"]:
        return "silent"
    elif day < p["detection_day"] + p["repair_duration"]:
        return "detected"
    return "fixed"


def error_today(day, p):
    """Error rate on a given day: constant, or growing by error_growth per day."""
    return min(1.0, p["error_rate"] * (1 + p["error_growth"]) ** day)


# =============================================================================
# STEP 3: MODULE 2 – THE DAIRY
# Each day the response gives two numbers, both as shares of the
# AI-dependent work:
#   lost  = work that does not get done (or gets done wrong)  -> lost output
#   wrong = work the faulty system gets wrong and nobody catches -> harm
# =============================================================================

def staff_and_switching(days_since_start, p, switch_share):
    ramp = min(1, (days_since_start + 1) / p["fallback_ramp_up"])
    staff = p["fallback_capacity"] * ramp
    switched = switch_share if days_since_start >= p["switch_time"] else 0
    return staff, switched


def check_quality(p):
    """Share of errors that checks catch: q = fallback capacity f by default."""
    if p.get("check_quality_fixed") is not None:
        return p["check_quality_fixed"]
    return min(1.0, p.get("check_quality_factor", 1.0) * p["fallback_capacity"])


_K, _U = np.meshgrid(np.linspace(0, 1, 21), np.linspace(0, 1, 21))


def best_mix(error, staff, switched, quality, effort, harm):
    """Keep part of the work on the faulty system, check part of it, do the
    rest by hand or on another system: the mix with the smallest total cost
    (lost work + harm from wrong work). Returns (lost, wrong)."""
    h = _K * _U                                   # checked work
    staff_left = staff - effort * h
    feasible = staff_left >= -1e-12
    wrong = h * error * (1 - quality) + (_K - h) * error
    shortfall = np.maximum(0, (1 - _K) - np.maximum(staff_left, 0) - switched)
    lost = wrong + shortfall
    cost = np.where(feasible, lost + harm * wrong, np.inf)
    i = np.unravel_index(np.argmin(cost), cost.shape)
    return float(lost[i]), float(wrong[i])


def response_today(day, phase, p, response):
    """(lost, wrong) as shares of the AI-dependent work, for one day."""
    if phase == "silent":                        # nobody knows yet
        e = error_today(day, p)
        return e, e
    if phase == "detected":
        days_since = day - p["detection_day"]
        staff, switched = staff_and_switching(days_since, p, p["switch_share"])
        e = error_today(day, p)
        if response == "shutdown":
            return max(0.0, 1 - staff - switched), 0.0
        if response == "keep":
            return e, e
        if response == "rule":                   # keep it all, check what staff can
            checked = min(1.0, staff / p["check_effort"]) if p["check_effort"] > 0 else 1.0
            w = checked * e * (1 - check_quality(p)) + (1 - checked) * e
            return w, w
        return best_mix(e, staff, switched, check_quality(p),
                        p["check_effort"], p["harm_per_error"])
    if phase == "cut":                           # deliberate cut-off
        staff, switched = staff_and_switching(
            day + p["warning_days"], p, p["switch_share"] * p["cutoff_switch_factor"])
        return max(0.0, 1 - staff - switched), 0.0
    return None                                  # "fixed": handled by recovery


# =============================================================================
# STEP 4: MODULE 3 – THE FARM (as before)
# =============================================================================

def farm_day(milk_in_tank, operability, phase, p):
    milk_available = milk_in_tank + p["milk_per_day"]
    factor = (1 + p["spare_capacity"]) if phase == "fixed" else 1
    collected = min(milk_available, operability * p["milk_per_day"] * factor)
    milk_left = milk_available - collected
    discarded = max(0, milk_left - p["tank_capacity"])
    return collected, milk_left - discarded, discarded


# =============================================================================
# STEP 5: THE DAILY SIMULATION
# =============================================================================

def run_model(p, trigger="failure", response="shutdown"):
    rows = []
    milk_in_tank, operability = p["start_tank"], 1.0
    a, value = p["ai_share"], p["milk_per_day"] * p["milk_price"]
    for day in range(SIM_DAYS):
        phase = ai_phase(day, p, trigger)
        out = response_today(day, phase, p, response)
        if out is None:                          # recovery after the repair
            operability = operability + p["recovery_speed"] * (1 - operability)
            wrong = 0.0
        else:
            lost, wrong = out
            operability = 1 - a * lost
        collected, stored, discarded = farm_day(milk_in_tank, operability, phase, p)
        milk_in_tank = stored
        harm_eur = p["harm_per_error"] * a * wrong * value       # NEW
        rows.append({
            "day": day, "ai_phase": phase,
            "dairy_operability": operability,
            "wrong_share": a * wrong,
            "milk_collected_kg": collected,
            "milk_stored_kg": stored,
            "milk_discarded_kg": discarded,
            "lost_output_eur": discarded * p["milk_price"],
            "harm_eur": harm_eur,
            "damage_eur": discarded * p["milk_price"] + harm_eur,
        })
    return pd.DataFrame(rows)


def damage(p, trigger="failure", response="shutdown"):
    return run_model(p, trigger, response)["damage_eur"].sum()


def run_all_variants(base=None, trigger="failure", response="shutdown"):
    return {name: run_model(make_parameters(s["providers"], s["skills"], base), trigger, response)
            for name, s in VARIANTS.items()}


def decompose(results):
    d = {name: t["damage_eur"].sum() for name, t in results.items()}
    price = d["Main scenario"] - d["Reference"]
    breadth = d["Practiced fallbacks"] - d["Reference"]
    depth = d["Diverse providers"] - d["Reference"]
    return {"damage": d, "price": price, "breadth": breadth, "depth": depth,
            "interaction": price - breadth - depth}


# =============================================================================
# STEP 6: TOLERATED DETERIORATION
# =============================================================================

def threshold_analytic(p):
    """Error level at which switching off is cheaper than keeping the system,
    for one day once manual work is fully ramped up and switching works:
        e* = (1 - covered) / (1 + h),  covered = min(1, f + s)."""
    covered = min(1.0, p["fallback_capacity"] + p["switch_share"])
    return (1 - covered) / (1 + p["harm_per_error"])


def threshold_simulated(p, against="keep", tol=1e-3):
    """Error level (constant over the failure) at which switching off does
    no more damage than the other response over the whole run, including
    buffers and ramp-up. Returns 0 if switching off wins even at tiny errors,
    1 if it never wins."""
    def gap(e):
        q = dict(p)
        q["error_rate"], q["error_growth"] = e, 0.0
        return damage(q, response="shutdown") - damage(q, response=against)
    lo, hi = 0.0, 1.0
    if gap(1e-4) <= 0:
        return 0.0
    if gap(1.0) > 0:
        return 1.0
    while hi - lo > tol:
        mid = (lo + hi) / 2
        if gap(mid) > 0:
            lo = mid
        else:
            hi = mid
    return (lo + hi) / 2


def days_to_threshold(threshold, e0, growth):
    """Days after the failure starts until a growing error rate reaches the
    threshold: e0 * (1 + g)^t = e*."""
    if e0 >= threshold:
        return 0.0
    if growth <= 0:
        return np.inf
    return np.log(threshold / e0) / np.log(1 + growth)
