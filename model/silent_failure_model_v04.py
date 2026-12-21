"""
the socieTAI – Silent failure model, version 0.4
=================================================

Builds on version 0.3 (input files, four variants, sensitivity screening).
New in version 0.4:

    1. RESPONSE AFTER DETECTION. Institutions no longer only switch the faulty
       AI system off. Three responses can be compared:
         - "shutdown":  switch it off, cover what people and other systems can
         - "keep":      keep using it unchecked until it is repaired
         - "best":      each day, keep a share of the work on the faulty system,
                        check part of it, and do the rest by hand: the best mix
                        (an upper bound on what institutions could achieve)
       Checking catches a share q of the errors, with q = fallback capacity f
       (the same people check and do the work by hand). Checking costs staff
       time (check_effort per unit), which is then missing for manual work.

    2. ERRORS THAT GET WORSE. The error rate can grow by error_growth per day
       (the misalignment case). 0 = constant errors, as before.

    3. A DELIBERATE CUT-OFF as a second trigger: the AI service stops entirely
       and everyone knows it at once; it lasts cutoff_duration days; with
       warning_days of notice, staff can start ramping up beforehand; a cut-off
       can hit several providers, so only cutoff_switch_factor of the switching
       options remain.

    4. ELASTICITIES as a standard output, next to the range screening.

All values are PLACEHOLDERS.

How to run:   python silent_failure_model_v04.py
Requires:     pandas, numpy and matplotlib
"""

import logging
from pathlib import Path

import numpy as np
import pandas as pd
import matplotlib.pyplot as plt


# =============================================================================
# STEP 1: READ THE INPUT FILES (as in version 0.3)
# =============================================================================

SIM_DAYS = 90
MODEL_FOLDER = Path(__file__).parent
INPUT_FOLDER = MODEL_FOLDER.parent / "inputs"
OUTPUT_FOLDER = MODEL_FOLDER.parent / "results" / "v04"

COUNTRY_FILE = "inputs_germany.csv"      # for the US: "inputs_us.csv"
SCENARIO_FILE = "scenario.csv"


def load_inputs():
    country = pd.read_csv(INPUT_FOLDER / COUNTRY_FILE, sep=";")
    scenario = pd.read_csv(INPUT_FOLDER / SCENARIO_FILE, sep=";")
    return pd.concat([country, scenario], ignore_index=True).set_index("parameter")


INPUTS = load_inputs()
BASE = INPUTS["value"].to_dict()


# =============================================================================
# STEP 2: THE FOUR VARIANTS (as in version 0.3)
# =============================================================================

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
# STEP 3: MODULE 1 – THE TRIGGER
# Two kinds of trigger now:
#   "failure": silent failure as before (silent -> detected -> fixed)
#   "cutoff":  the AI service stops, known at once (cut -> fixed)
# =============================================================================

def ai_phase(day, p, trigger="failure"):
    if trigger == "cutoff":
        return "cut" if day < p["cutoff_duration"] else "fixed"
    if day < p["detection_day"]:
        return "silent"
    elif day < p["detection_day"] + p["repair_duration"]:
        return "detected"
    else:
        return "fixed"


def error_today(day, p):
    """NEW: the error rate on a given day. With error_growth = 0 it stays
    at error_rate; with growth it rises each day, up to 1 (everything wrong)."""
    return min(1.0, p["error_rate"] * (1 + p["error_growth"]) ** day)


# =============================================================================
# STEP 4: MODULE 2 – THE DAIRY'S OPERABILITY
# The core is now the "loss": the share of the AI-dependent work that does
# not get done (or gets done wrong). Operability = 1 - a * loss.
# =============================================================================

def staff_and_switching(days_since_start, p, switch_share):
    """How much people can do by hand, and how much can move to another
    system, a given number of days after the response started."""
    ramp = min(1, (days_since_start + 1) / p["fallback_ramp_up"])
    staff = p["fallback_capacity"] * ramp
    switched = switch_share if days_since_start >= p["switch_time"] else 0
    return staff, switched


def loss_shutdown(staff, switched):
    """Switch the AI system off: people and other systems cover what they can."""
    return max(0.0, 1 - staff - switched)


def loss_keep(error):
    """Keep using the faulty system unchecked: its errors are lost work."""
    return error


# The grid of choices for the best mix: k = share of the AI-dependent work that
# stays on the faulty system; u = share of that work that is checked.
_K, _U = np.meshgrid(np.linspace(0, 1, 21), np.linspace(0, 1, 21))


def loss_best(error, staff, switched, quality, effort):
    """Keep and check: try every mix and take the one with the smallest loss.

    For a mix (k, u):
      - checked work  h = k * u   catches a share 'quality' of its errors,
                                  and costs 'effort' staff time per unit
      - unchecked work k - h      keeps all its errors
      - the rest 1 - k            is done by hand (with the staff time left
                                  after checking) or on another system
    """
    h = _K * _U
    staff_left = staff - effort * h
    feasible = staff_left >= -1e-12
    loss = (h * error * (1 - quality)
            + (_K - h) * error
            + np.maximum(0, (1 - _K) - np.maximum(staff_left, 0) - switched))
    loss = np.where(feasible, loss, np.inf)
    return float(loss.min())


def check_quality(p):
    """Share of errors that checks catch. Default: q = fallback capacity f.
    For robustness tests: 'check_quality_factor' scales it (q = factor x f),
    and 'check_quality_fixed' sets it independently of skills."""
    if p.get("check_quality_fixed") is not None:
        return p["check_quality_fixed"]
    return min(1.0, p.get("check_quality_factor", 1.0) * p["fallback_capacity"])


def dairy_operability(day, phase, operability_yesterday, p, trigger, response):
    """Module 2: the dairy's operability (between 0 and 1) on a given day."""
    a = p["ai_share"]

    if phase == "silent":                      # nobody knows yet: AI used unchecked
        return 1 - a * error_today(day, p)

    if phase == "detected":                    # failure known, repair under way
        days_since = day - p["detection_day"]
        staff, switched = staff_and_switching(days_since, p, p["switch_share"])
        error = error_today(day, p)
        if response == "shutdown":
            loss = loss_shutdown(staff, switched)
        elif response == "keep":
            loss = loss_keep(error)
        elif response == "rule":               # simple rule: keep it all, check what staff can
            quality = check_quality(p)
            checked = min(1.0, staff / p["check_effort"]) if p["check_effort"] > 0 else 1.0
            loss = checked * error * (1 - quality) + (1 - checked) * error
        else:                                  # "best"
            loss = loss_best(error, staff, switched,
                             quality=check_quality(p), effort=p["check_effort"])
        return 1 - a * loss

    if phase == "cut":                         # cut-off: no AI output at all
        days_since = day + p["warning_days"]   # warning = a head start for staff
        staff, switched = staff_and_switching(
            days_since, p, p["switch_share"] * p["cutoff_switch_factor"])
        return 1 - a * loss_shutdown(staff, switched)

    # phase == "fixed": close a share k of the remaining gap each day
    return operability_yesterday + p["recovery_speed"] * (1 - operability_yesterday)


# =============================================================================
# STEP 5: MODULE 3 – THE FARM (unchanged)
# =============================================================================

def farm_day(milk_in_tank, operability, phase, p):
    milk_available = milk_in_tank + p["milk_per_day"]
    if phase == "fixed":
        collection_capacity = operability * p["milk_per_day"] * (1 + p["spare_capacity"])
    else:
        collection_capacity = operability * p["milk_per_day"]
    collected = min(milk_available, collection_capacity)
    milk_left = milk_available - collected
    discarded = max(0, milk_left - p["tank_capacity"])
    stored = milk_left - discarded
    return collected, stored, discarded


# =============================================================================
# STEP 6: THE DAILY SIMULATION
# Two new settings: which trigger, and which response after detection.
# =============================================================================

def run_model(p, trigger="failure", response="shutdown"):
    rows = []
    milk_in_tank = p["start_tank"]
    operability = 1.0
    for day in range(SIM_DAYS):
        phase = ai_phase(day, p, trigger)
        operability = dairy_operability(day, phase, operability, p, trigger, response)
        collected, stored, discarded = farm_day(milk_in_tank, operability, phase, p)
        milk_in_tank = stored
        rows.append({
            "day": day, "ai_phase": phase,
            "dairy_operability": round(operability, 3),
            "milk_collected_kg": round(collected, 1),
            "milk_stored_kg": round(stored, 1),
            "milk_discarded_kg": round(discarded, 1),
            "discarded_value_eur": round(discarded * p["milk_price"], 2),
        })
    return pd.DataFrame(rows)


def damage(p, trigger="failure", response="shutdown"):
    """Total damage of one run: value of discarded milk per farm (EUR)."""
    return run_model(p, trigger, response)["discarded_value_eur"].sum()


def run_all_variants(base=None, trigger="failure", response="shutdown"):
    return {name: run_model(make_parameters(s["providers"], s["skills"], base),
                            trigger, response)
            for name, s in VARIANTS.items()}


def decompose(results):
    d = {name: table["discarded_value_eur"].sum() for name, table in results.items()}
    price = d["Main scenario"] - d["Reference"]
    breadth = d["Practiced fallbacks"] - d["Reference"]
    depth = d["Diverse providers"] - d["Reference"]
    return {"damage": d, "price": price, "breadth": breadth, "depth": depth,
            "interaction": price - breadth - depth}


# =============================================================================
# STEP 7: SENSITIVITY – SCREENING AND ELASTICITIES (default: silent failure,
# shutdown response, as in version 0.3)
# =============================================================================

def screening():
    """Each parameter at its min and its max, one at a time."""
    baseline = decompose(run_all_variants())
    rows = []
    for name, row in INPUTS.iterrows():
        if pd.isna(row["min"]) or pd.isna(row["max"]):
            continue
        result = {"parameter": name, "label": row["label"], "symbol": row["symbol"],
                  "min": row["min"], "value": row["value"], "max": row["max"]}
        for end in ("min", "max"):
            base = dict(BASE)
            base[name] = row[end]
            res = decompose(run_all_variants(base))
            result[f"main_damage_at_{end}"] = res["damage"]["Main scenario"]
            result[f"interaction_at_{end}"] = res["interaction"]
        rows.append(result)
    table = pd.DataFrame(rows)
    table["main_damage_swing"] = (table["main_damage_at_max"] - table["main_damage_at_min"]).abs()
    table["interaction_swing"] = (table["interaction_at_max"] - table["interaction_at_min"]).abs()
    return table.sort_values("main_damage_swing", ascending=False), baseline


def elasticities(step=0.10):
    """NEW: % change in damage and interaction per % change in each parameter
    (each parameter 10 % up and 10 % down, around its normal value)."""
    baseline = decompose(run_all_variants())
    rows = []
    for name, row in INPUTS.iterrows():
        if pd.isna(row["min"]) or row["value"] == 0:
            continue                         # a zero value has no % change
        out = {}
        for sign in (-1, 1):
            base = dict(BASE)
            base[name] = row["value"] * (1 + sign * step)
            out[sign] = decompose(run_all_variants(base))
        def el(get):
            b = get(baseline)
            return np.nan if b == 0 else (get(out[1]) - get(out[-1])) / b / (2 * step)
        rows.append({"parameter": name, "label": row["label"], "symbol": row["symbol"],
                     "elasticity_main_damage": el(lambda r: r["damage"]["Main scenario"]),
                     "elasticity_interaction": el(lambda r: r["interaction"])})
    t = pd.DataFrame(rows)
    return t.reindex(t["elasticity_main_damage"].abs().sort_values(ascending=False).index)


# =============================================================================
# STEP 8: THE NEW ANALYSES
# =============================================================================

F_GRID = np.round(np.linspace(0, 1, 21), 2)
RESPONSES = {"shutdown": "Switch it off", "keep": "Keep it running, unchecked",
             "best": "Keep part of it and check (best mix)"}


def analysis_responses():
    """A. Damage of each response, depending on fallback capacity f
    (few providers, detection on day 4)."""
    rows = []
    for f in F_GRID:
        p = make_parameters("few", "eroded")
        p["fallback_capacity"] = f
        rows.append({"f": f, **{r: damage(p, response=r) for r in RESPONSES}})
    return pd.DataFrame(rows)


G_GRID = np.round(np.linspace(0, 0.2, 41), 3)


def analysis_escalation():
    """B. Errors that get worse. For each fallback capacity f: from which
    daily error growth on is switching off better than keeping the system?"""
    curves = {}
    for skills in ("eroded", "intact"):
        rows = []
        for g in G_GRID:
            p = make_parameters("few", skills)
            p["error_growth"] = g
            rows.append({"g": g, **{r: damage(p, response=r) for r in RESPONSES}})
        curves[skills] = pd.DataFrame(rows)

    breakeven = []
    for f in F_GRID:
        g_star = np.nan
        for g in G_GRID:
            p = make_parameters("few", "eroded")
            p["fallback_capacity"], p["error_growth"] = f, g
            if damage(p, response="shutdown") <= damage(p, response="keep"):
                g_star = g
                break
        breakeven.append({"f": f, "breakeven_growth": g_star})
    return curves, pd.DataFrame(breakeven)


W_GRID = np.arange(0, 15)


def analysis_cutoff():
    """C. A deliberate cut-off: the four variants, and the value of warning."""
    parts_failure = decompose(run_all_variants(trigger="failure"))
    parts_cutoff = decompose(run_all_variants(trigger="cutoff"))
    rows = []
    for w in W_GRID:
        row = {"warning_days": w}
        for skills in ("eroded", "intact"):
            p = make_parameters("few", skills)
            p["warning_days"] = w
            row[skills] = damage(p, trigger="cutoff")
        rows.append(row)
    return parts_failure, parts_cutoff, pd.DataFrame(rows)


# =============================================================================
# STEP 9: CHARTS (socieTAI corporate design)
# =============================================================================

PLUM, DARK_GREY, LIGHT_GREY, MID_GREY = "#741B47", "#434343", "#999999", "#888888"
NOTE = "Placeholder values; few providers unless stated. Shows mechanisms, not real damage."


def setup_fonts():
    plt.rcParams["font.family"] = "sans-serif"
    plt.rcParams["font.sans-serif"] = ["Century Gothic", "TeX Gyre Adventor", "Avenir",
                                       "Futura", "Arial", "DejaVu Sans"]
    logging.getLogger("matplotlib.font_manager").setLevel(logging.ERROR)


def style_axes(ax):
    for side in ("top", "right"):
        ax.spines[side].set_visible(False)
    for side in ("left", "bottom"):
        ax.spines[side].set_color(LIGHT_GREY)
    ax.tick_params(colors=MID_GREY, labelsize=9)
    ax.yaxis.grid(True, color=LIGHT_GREY, alpha=0.3, lw=0.6)
    ax.set_axisbelow(True)


def add_header(fig, label, title, note, left=0.07):
    header = fig.text(left, 0.955, "the socieTAI", color=PLUM, fontsize=9)
    fig.canvas.draw()
    end_x = fig.transFigure.inverted().transform((header.get_window_extent().x1, 0))[0]
    fig.text(end_x, 0.955, " – an independent research project on societal preparedness",
             color=LIGHT_GREY, fontsize=9)
    fig.text(left, 0.905, label, color=PLUM, fontsize=9)
    fig.text(left, 0.86, title, color=LIGHT_GREY, fontsize=15, fontweight="bold")
    fig.text(left, 0.025, note, color=MID_GREY, fontsize=9, style="italic")


STYLE = {"shutdown": dict(color=PLUM, lw=2.4, ls="-"),
         "keep": dict(color=MID_GREY, lw=1.8, ls="--"),
         "best": dict(color=DARK_GREY, lw=1.8, ls="-")}


def chart_responses(table, path):
    setup_fonts()
    fig, ax = plt.subplots(figsize=(10, 6.4))
    fig.subplots_adjust(top=0.76, bottom=0.14, left=0.09, right=0.97)
    for r, label in RESPONSES.items():
        ax.plot(table["f"], table[r], label=label, **STYLE[r])
    ax.axvline(BASE["fallback_capacity"], color=LIGHT_GREY, ls=":", lw=1)
    ax.text(BASE["fallback_capacity"] + 0.01, ax.get_ylim()[1] * 0.95, "eroded skills",
            color=MID_GREY, fontsize=9, style="italic")
    ax.axvline(BASE["fallback_capacity_intact"], color=LIGHT_GREY, ls=":", lw=1)
    ax.text(BASE["fallback_capacity_intact"] + 0.01, ax.get_ylim()[1] * 0.95, "intact skills",
            color=MID_GREY, fontsize=9, style="italic")
    ax.set_xlim(0, 1)
    ax.set_ylim(bottom=0)
    ax.set_xlabel("Fallback capacity f (= also the share of errors that checks catch)",
                  color=DARK_GREY, fontsize=10)
    ax.set_ylabel("Damage per farm (EUR)", color=DARK_GREY, fontsize=10)
    ax.legend(frameon=False, loc="center right", labelcolor=DARK_GREY, fontsize=9.5)
    style_axes(ax)
    add_header(fig, "MODEL VERSION 0.4  ·  RESPONSE AFTER DETECTION",
               "Switch off, keep, or keep and check?", NOTE)
    fig.savefig(path, dpi=200, facecolor="white")
    plt.close(fig)


def chart_escalation(curves, breakeven, path):
    setup_fonts()
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(13, 6.2))
    fig.subplots_adjust(top=0.76, bottom=0.14, left=0.07, right=0.97, wspace=0.25)
    t = curves["eroded"]
    for r, label in RESPONSES.items():
        ax1.plot(t["g"] * 100, t[r], label=label, **STYLE[r])
    ax1.set_xlabel("Daily growth of the error rate (%)", color=DARK_GREY, fontsize=10)
    ax1.set_ylabel("Damage per farm (EUR)", color=DARK_GREY, fontsize=10)
    ax1.set_title("Eroded skills: damage as errors get worse", loc="left",
                  color=LIGHT_GREY, fontsize=11.5, fontweight="bold")
    ax1.set_xlim(0, 20)
    ax1.set_ylim(bottom=0)
    ax1.legend(frameon=False, loc="upper left", labelcolor=DARK_GREY, fontsize=9)
    style_axes(ax1)

    b = breakeven.dropna()
    ax2.plot(b["f"], b["breakeven_growth"] * 100, color=PLUM, lw=2.4)
    ax2.fill_between(b["f"], b["breakeven_growth"] * 100, 0, color=PLUM, alpha=0.12, lw=0)
    ax2.text(0.32, 2.0, "below the line:\nkeeping the faulty system\ndoes less damage than\nswitching it off",
             color=PLUM, fontsize=9)
    ax2.text(0.01, 9, "below\nf = 0.15:\nswitching\noff never\npays in\nthe range\ntested", color=MID_GREY,
             fontsize=8.5, style="italic", va="center")
    ax2.set_xlim(0, 1)
    ax2.set_ylim(bottom=0)
    ax2.set_xlabel("Fallback capacity f", color=DARK_GREY, fontsize=10)
    ax2.set_ylabel("Tolerated error growth per day (%)", color=DARK_GREY, fontsize=10)
    ax2.set_title("How much deterioration is rational to tolerate", loc="left",
                  color=LIGHT_GREY, fontsize=11.5, fontweight="bold")
    style_axes(ax2)
    add_header(fig, "MODEL VERSION 0.4  ·  ERRORS THAT GET WORSE",
               "The less people can do, the worse a system they keep running",
               NOTE + " Compares switching off with keeping the system unchecked.")
    fig.savefig(path, dpi=200, facecolor="white")
    plt.close(fig)


def chart_cutoff(parts_failure, parts_cutoff, warning, path):
    setup_fonts()
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(13, 6.2))
    fig.subplots_adjust(top=0.76, bottom=0.16, left=0.07, right=0.97, wspace=0.25)
    keys = [("breadth", "Few providers\nalone"), ("depth", "Eroded skills\nalone"),
            ("interaction", "Extra from\nthe combination")]
    x = np.arange(len(keys))
    ax1.bar(x - 0.19, [parts_failure[k] for k, _ in keys], width=0.36, color=LIGHT_GREY,
            label="Silent failure")
    ax1.bar(x + 0.19, [parts_cutoff[k] for k, _ in keys], width=0.36, color=PLUM,
            label="Deliberate cut-off (14 days)")
    ax1.set_xticks(x)
    ax1.set_xticklabels([l for _, l in keys], color=DARK_GREY, fontsize=9.5)
    ax1.set_ylabel("Extra damage per farm vs. best case (EUR)", color=DARK_GREY, fontsize=10)
    ax1.set_title("The price of dependency, by trigger", loc="left",
                  color=LIGHT_GREY, fontsize=11.5, fontweight="bold")
    ax1.legend(frameon=False, loc="upper left", labelcolor=DARK_GREY, fontsize=9)
    style_axes(ax1)

    ax2.plot(warning["warning_days"], warning["eroded"], color=PLUM, lw=2.4,
             label="Eroded skills")
    ax2.plot(warning["warning_days"], warning["intact"], color=DARK_GREY, lw=1.8,
             label="Intact skills")
    ax2.set_xlabel("Days of advance warning", color=DARK_GREY, fontsize=10)
    ax2.set_ylabel("Damage per farm (EUR)", color=DARK_GREY, fontsize=10)
    ax2.set_title("What advance warning is worth", loc="left",
                  color=LIGHT_GREY, fontsize=11.5, fontweight="bold")
    ax2.set_xlim(0, W_GRID[-1])
    ax2.set_ylim(bottom=0)
    ax2.legend(frameon=False, loc="upper right", labelcolor=DARK_GREY, fontsize=9)
    style_axes(ax2)
    add_header(fig, "MODEL VERSION 0.4  ·  DELIBERATE CUT-OFF",
               "Stopping AI on purpose: the same dependencies set the price", NOTE)
    fig.savefig(path, dpi=200, facecolor="white")
    plt.close(fig)


# =============================================================================
# STEP 10: RUN EVERYTHING
# =============================================================================

def print_parts(title, parts):
    print(f"\n{title}")
    for name, value in parts["damage"].items():
        print(f"  {name:<22}{value:>8,.0f}")
    for k in ("breadth", "depth", "interaction", "price"):
        print(f"  {k:<22}{parts[k]:>8,.0f}")


if __name__ == "__main__":
    OUTPUT_FOLDER.mkdir(parents=True, exist_ok=True)
    pd.set_option("display.width", 160)

    # Default run: must reproduce version 0.3 (silent failure, shutdown, g = 0)
    print_parts("Silent failure, switch off (as v0.3):", decompose(run_all_variants()))
    for r in ("keep", "best"):
        print_parts(f"Silent failure, response = {r}:",
                    decompose(run_all_variants(response=r)))

    table, _ = screening()
    table.to_csv(OUTPUT_FOLDER / "model_v04_screening.csv", index=False, sep=";", decimal=",")
    el = elasticities()
    el.to_csv(OUTPUT_FOLDER / "model_v04_elasticities.csv", index=False, sep=";", decimal=",")
    print("\nElasticities:\n", el.round(2).to_string(index=False))

    resp = analysis_responses()
    resp.to_csv(OUTPUT_FOLDER / "model_v04_responses.csv", index=False, sep=";", decimal=",")
    print("\nResponses vs f:\n", resp.round(0).to_string(index=False))
    chart_responses(resp, OUTPUT_FOLDER / "model_v04_responses_chart.png")

    curves, breakeven = analysis_escalation()
    curves["eroded"].to_csv(OUTPUT_FOLDER / "model_v04_escalation_eroded.csv", index=False, sep=";", decimal=",")
    curves["intact"].to_csv(OUTPUT_FOLDER / "model_v04_escalation_intact.csv", index=False, sep=";", decimal=",")
    breakeven.to_csv(OUTPUT_FOLDER / "model_v04_breakeven_growth.csv", index=False, sep=";", decimal=",")
    print("\nBreak-even error growth vs f:\n", breakeven.to_string(index=False))
    chart_escalation(curves, breakeven, OUTPUT_FOLDER / "model_v04_escalation_chart.png")

    pf, pc, warn = analysis_cutoff()
    print_parts("Cut-off (14 days, no warning):", pc)
    warn.to_csv(OUTPUT_FOLDER / "model_v04_cutoff_warning.csv", index=False, sep=";", decimal=",")
    print("\nWarning value:\n", warn.round(0).to_string(index=False))
    chart_cutoff(pf, pc, warn, OUTPUT_FOLDER / "model_v04_cutoff_chart.png")
    print(f"\nSaved results to {OUTPUT_FOLDER}")
