"""
the socieTAI – Silent failure model, version 0.2
=================================================

Same model as version 0.1 (modules 1 to 3: silent failure, the dairy, one
average dairy farm), now run under the FOUR VARIANTS from the scenario brief:

                        Many providers         Few providers
    Intact skills       Reference              Practiced fallbacks
    Eroded skills       Diverse providers      Main scenario

From the four runs, the model calculates:
    - the price of dependency:  damage(main) - damage(reference)
    - the breadth effect:       what few providers add       (practiced fallbacks - reference)
    - the depth effect:         what eroded skills add        (diverse providers - reference)
    - the interaction:          the extra damage that appears only when both
                                come together (price of dependency - breadth - depth)

What is new compared with version 0.1:
    STEP 1  parameters are now bundled: one base set, plus what changes per variant
    STEP 2-4  the module functions read their parameters from that bundle ("p")
    STEP 6  a decomposition of the damage
    STEP 7  a new chart comparing the variants

All values are PLACEHOLDERS. Only milk at one dairy is modeled, so the results
show the mechanism, not the size of the real damage.

How to run:   python silent_failure_model_v02.py
Requires:     pandas and matplotlib   (pip install pandas matplotlib)
"""

import logging
from pathlib import Path

import pandas as pd
import matplotlib.pyplot as plt


# =============================================================================
# STEP 1: PARAMETERS
# In version 0.1, every parameter was a separate line. Now they sit in a
# dictionary, a "bundle" of named values. That lets us run the same model
# several times with different bundles.
# =============================================================================

SIM_DAYS = 90                # number of simulated days (day 0 = failure day)

# --- Base parameters: the same in all four variants -------------------------
BASE = {
    # Module 1: the silent failure
    "error_rate": 0.2,           # e    share of the AI's planning output that is wrong
    "fix_day": 14,               # T    day on which the AI system is repaired
    # Module 2: the dairy
    "ai_share": 0.7,             # a    share of the dairy's planning that runs on the AI
    "fallback_ramp_up": 3,       # r    days until manual fallback reaches full capacity
    "recovery_speed": 0.3,       # k    share of the remaining gap closed per day after the fix
    "spare_capacity": 0.2,       #      extra truck capacity after the fix, to clear backlogs
    # Module 3: the average dairy farm
    "milk_per_day": 1_500,       #      kg per farm and day (about 5,700 t / 3,800 farms)
    "tank_days": 2,              #      the milk tank holds about two days of milk
    "milk_price": 0.50,          #      EUR per kg, placeholder farm-gate price
}

# --- What skills change (depth) -----------------------------------------------
# Following the brief: intact skills mean more work can be done by hand,
# AND the failure is noticed sooner (after 1 day instead of 4).
SKILLS = {
    "eroded": {"fallback_capacity": 0.3, "detection_day": 4},   # f, t_d
    "intact": {"fallback_capacity": 0.8, "detection_day": 1},
}

# --- What providers change (breadth) ------------------------------------------
# Many providers mean more work can move to another AI system, and faster.
PROVIDERS = {
    "few":  {"switch_share": 0.1, "switch_time": 7},            # s, t_s
    "many": {"switch_share": 0.6, "switch_time": 3},
}

# --- The four variants: one combination of providers and skills each --------
VARIANTS = {
    "Main scenario":       {"providers": "few",  "skills": "eroded"},
    "Diverse providers":   {"providers": "many", "skills": "eroded"},
    "Practiced fallbacks": {"providers": "few",  "skills": "intact"},
    "Reference":           {"providers": "many", "skills": "intact"},
}

REGION_FARMS = 3_800         # dairy farms in the region (chapter 4)
CHART_LAST_DAY = 30          # the chart shows days 0 to 30
OUTPUT_FOLDER = Path(__file__).parent


def make_parameters(providers, skills):
    """Build the full parameter bundle for one variant.

    Start from the base values, then add the provider and skill values.
    The result is one dictionary holding every parameter the model needs.
    """
    p = dict(BASE)                    # a copy, so BASE itself is never changed
    p.update(PROVIDERS[providers])
    p.update(SKILLS[skills])
    p["tank_capacity"] = p["tank_days"] * p["milk_per_day"]   # kg
    return p


# =============================================================================
# STEP 2: MODULE 1 – SILENT FAILURE AND DETECTION
# Unchanged from version 0.1, except that the parameters now come from "p".
# =============================================================================

def ai_phase(day, p):
    """Return the phase the AI system is in on a given day."""
    if day < p["detection_day"]:
        return "silent"
    elif day < p["fix_day"]:
        return "detected"
    else:
        return "fixed"


# =============================================================================
# STEP 3: MODULE 2 – THE DAIRY'S OPERABILITY
# Unchanged from version 0.1, except that the parameters now come from "p".
# =============================================================================

def dairy_operability(day, phase, operability_yesterday, p):
    """Return the dairy's operability (between 0 and 1) on a given day."""

    if phase == "silent":
        # Formula from chapter 5: operability = 1 - a * e
        return 1 - p["ai_share"] * p["error_rate"]

    if phase == "detected":
        days_since_detection = day - p["detection_day"]

        # Manual fallback builds up over r days, up to f.
        ramp = min(1, (days_since_detection + 1) / p["fallback_ramp_up"])
        fallback = p["fallback_capacity"] * ramp

        # Switching to another AI system becomes available after t_s days.
        if days_since_detection >= p["switch_time"]:
            switched = p["switch_share"]
        else:
            switched = 0

        # Share of the AI-dependent work that is covered (at most 100 %).
        covered = min(1, fallback + switched)

        # Formula from chapter 5: operability = 1 - a * (1 - covered)
        return 1 - p["ai_share"] * (1 - covered)

    # phase == "fixed": close a share k of the remaining gap each day.
    return operability_yesterday + p["recovery_speed"] * (1 - operability_yesterday)


# =============================================================================
# STEP 4: MODULE 3 – THE AVERAGE DAIRY FARM
# Unchanged from version 0.1, except that the parameters now come from "p".
# =============================================================================

def farm_day(milk_in_tank, operability, phase, p):
    """Simulate one day on the farm. Returns collected, stored, discarded (kg)."""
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
# STEP 5: THE DAILY SIMULATION
# Same loop as in version 0.1. It now takes a parameter bundle "p", so it can
# be run once for each variant.
# =============================================================================

def run_model(p):
    """Run the model for SIM_DAYS days with parameters p; return the daily table."""
    rows = []
    milk_in_tank = 0.0
    operability = 1.0

    for day in range(SIM_DAYS):
        phase = ai_phase(day, p)                                       # module 1
        operability = dairy_operability(day, phase, operability, p)    # module 2
        collected, stored, discarded = farm_day(milk_in_tank,          # module 3
                                                operability, phase, p)
        milk_in_tank = stored

        rows.append({
            "day": day,
            "ai_phase": phase,
            "dairy_operability": round(operability, 3),
            "milk_produced_kg": p["milk_per_day"],
            "milk_collected_kg": round(collected, 1),
            "milk_stored_kg": round(stored, 1),
            "milk_discarded_kg": round(discarded, 1),
            "discarded_value_eur": round(discarded * p["milk_price"], 2),
        })

    table = pd.DataFrame(rows)
    table["discarded_cumulative_kg"] = table["milk_discarded_kg"].cumsum()
    return table


def run_all_variants():
    """Run the model once per variant. Returns a dictionary: name -> daily table."""
    results = {}
    for name, setting in VARIANTS.items():
        p = make_parameters(setting["providers"], setting["skills"])
        results[name] = run_model(p)
    return results


# =============================================================================
# STEP 6: SUMMARY AND DECOMPOSITION
# Total damage per variant, then the split into breadth, depth and interaction.
# Damage here = value of discarded milk only.
# =============================================================================

def summarize(results):
    """One row per variant with the key numbers."""
    rows = []
    for name, table in results.items():
        discard_days = table.loc[table["milk_discarded_kg"] > 0, "day"]
        rows.append({
            "variant": name,
            "providers": VARIANTS[name]["providers"],
            "skills": VARIANTS[name]["skills"],
            "discarded_kg_per_farm": round(table["milk_discarded_kg"].sum()),
            "damage_eur_per_farm": round(table["discarded_value_eur"].sum()),
            "damage_eur_region": round(table["discarded_value_eur"].sum() * REGION_FARMS),
            "first_discard_day": int(discard_days.min()) if len(discard_days) else None,
            "lowest_operability": table["dairy_operability"].min(),
        })
    return pd.DataFrame(rows).set_index("variant")


def decompose(summary, column="damage_eur_per_farm"):
    """Split the price of dependency into breadth, depth and interaction.

    Both effects are measured against the reference case (many providers,
    intact skills), as in the brief:
        breadth     = practiced fallbacks - reference   (only providers are few)
        depth       = diverse providers   - reference   (only skills are eroded)
        interaction = what is left over when both come together
    """
    d = summary[column]
    price = d["Main scenario"] - d["Reference"]
    breadth = d["Practiced fallbacks"] - d["Reference"]
    depth = d["Diverse providers"] - d["Reference"]
    interaction = price - breadth - depth
    return {
        "Reference damage": d["Reference"],
        "Breadth effect (few providers)": breadth,
        "Depth effect (eroded skills)": depth,
        "Interaction (both together)": interaction,
        "Price of dependency": price,
        "Main scenario damage": d["Main scenario"],
    }


def print_summary(summary, parts):
    pd.set_option("display.width", 160)
    print("\nDamage per variant (discarded milk only, placeholder parameters)")
    print("-" * 70)
    print(summary.to_string())

    print("\nDecomposition of the price of dependency (EUR per farm)")
    print("-" * 70)
    for label, value in parts.items():
        print(f"{label:<36}{value:>12,.0f}   region: {value * REGION_FARMS:>14,.0f}")


# =============================================================================
# STEP 7: THE CHART (socieTAI corporate design)
# Left: discarded milk adding up over time, one line per variant.
# Right: how the price of dependency splits into breadth, depth and interaction.
# =============================================================================

PLUM, DARK_GREY, LIGHT_GREY, MID_GREY = "#741B47", "#434343", "#999999", "#888888"

# Line style per variant: the main scenario in plum, the rest in greys.
LINE_STYLES = {
    "Main scenario":       {"color": PLUM,       "ls": "-",  "lw": 2.6},
    "Diverse providers":   {"color": DARK_GREY,  "ls": "--", "lw": 1.8},
    "Practiced fallbacks": {"color": MID_GREY,   "ls": "-.", "lw": 1.8},
    "Reference":           {"color": LIGHT_GREY, "ls": ":",  "lw": 2.2},
}


def style_axes(ax):
    """Thin light grey axes, no box."""
    for side in ("top", "right"):
        ax.spines[side].set_visible(False)
    for side in ("left", "bottom"):
        ax.spines[side].set_color(LIGHT_GREY)
    ax.tick_params(colors=MID_GREY, labelsize=9)


def make_chart(results, parts, path):
    plt.rcParams["font.family"] = "sans-serif"
    plt.rcParams["font.sans-serif"] = ["Century Gothic", "Avenir", "Futura",
                                       "Arial", "DejaVu Sans"]
    logging.getLogger("matplotlib.font_manager").setLevel(logging.ERROR)

    fig, (ax_line, ax_bar) = plt.subplots(
        1, 2, figsize=(13, 6.2), gridspec_kw={"width_ratios": [1, 1.2]})
    fig.subplots_adjust(top=0.76, bottom=0.19, left=0.07, right=0.97, wspace=0.32)

    # --- Left panel: cumulative discarded milk per variant -------------------
    for name, table in results.items():
        data = table[table["day"] <= CHART_LAST_DAY]
        ax_line.plot(data["day"], data["discarded_cumulative_kg"],
                     label=name, **LINE_STYLES[name])
    ax_line.set_xlim(0, CHART_LAST_DAY)
    ax_line.set_ylim(bottom=0)
    ax_line.set_xlabel("Days after the failure", color=DARK_GREY, fontsize=10)
    ax_line.set_ylabel("Discarded milk per farm, cumulative (kg)",
                       color=DARK_GREY, fontsize=10)
    ax_line.set_title("Discarded milk over time", loc="left",
                      color=LIGHT_GREY, fontsize=12, fontweight="bold")
    ax_line.legend(frameon=False, loc="upper left", labelcolor=DARK_GREY, fontsize=9)
    style_axes(ax_line)

    # --- Right panel: waterfall of the damage --------------------------------
    # Each step stands on top of the previous ones; the last bar is the total.
    steps = [
        ("Reference", parts["Reference damage"], LIGHT_GREY),
        ("+ Breadth\nfew\nproviders", parts["Breadth effect (few providers)"], MID_GREY),
        ("+ Depth\neroded\nskills", parts["Depth effect (eroded skills)"], DARK_GREY),
        ("+ Inter-\naction\nboth\ntogether", parts["Interaction (both together)"], PLUM),
    ]
    bottom = 0
    labels = []
    for i, (label, value, color) in enumerate(steps):
        ax_bar.bar(i, value, bottom=bottom, color=color, width=0.62)
        ax_bar.text(i, bottom + value + 25, f"{value:,.0f}", ha="center",
                    color=DARK_GREY, fontsize=9)
        bottom += value
        labels.append(label)
    # Total bar: the main scenario, outlined in plum.
    total = parts["Main scenario damage"]
    ax_bar.bar(len(steps), total, color="white", edgecolor=PLUM, lw=1.6, width=0.62)
    ax_bar.text(len(steps), total + 25, f"{total:,.0f}", ha="center",
                color=PLUM, fontsize=9, fontweight="bold")
    labels.append("= Main\nscenario")

    # Bracket showing the price of dependency (main minus reference).
    x_br = len(steps) + 0.48
    ref = parts["Reference damage"]
    ax_bar.plot([x_br, x_br], [ref, total], color=PLUM, lw=1)
    ax_bar.text(x_br + 0.08, (ref + total) / 2,
                f"Price of\ndependency\n{parts['Price of dependency']:,.0f}",
                color=PLUM, fontsize=9, va="center")

    ax_bar.set_xticks(range(len(labels)))
    ax_bar.set_xticklabels(labels, fontsize=8.5, color=DARK_GREY, linespacing=1.1)
    ax_bar.set_xlim(-0.6, len(steps) + 1.3)
    ax_bar.set_ylim(0, total * 1.15)
    ax_bar.set_ylabel("Value of discarded milk per farm (EUR)",
                      color=DARK_GREY, fontsize=10)
    ax_bar.set_title("How the damage splits up", loc="left",
                     color=LIGHT_GREY, fontsize=12, fontweight="bold")
    style_axes(ax_bar)

    # --- Header and notes -----------------------------------------------------
    header = fig.text(0.07, 0.955, "the socieTAI", color=PLUM, fontsize=9)
    fig.canvas.draw()
    end_x = fig.transFigure.inverted().transform(
        (header.get_window_extent().x1, 0))[0]
    fig.text(end_x, 0.955, " – an independent research project on societal preparedness",
             color=LIGHT_GREY, fontsize=9)
    fig.text(0.07, 0.905, "MODEL VERSION 0.2  ·  FOUR VARIANTS", color=PLUM, fontsize=9)
    fig.text(0.07, 0.86, "The price of dependency: one dairy, one average farm",
             color=LIGHT_GREY, fontsize=15, fontweight="bold")
    fig.text(0.07, 0.03, "Placeholder parameters. Only milk at one dairy is modeled: "
             "the chart shows the mechanism, not the size of the real damage.",
             color=MID_GREY, fontsize=9, style="italic")

    fig.savefig(path, dpi=200, facecolor="white")
    plt.close(fig)


# =============================================================================
# STEP 8: RUN EVERYTHING
# =============================================================================

if __name__ == "__main__":
    results = run_all_variants()
    summary = summarize(results)
    parts = decompose(summary)
    print_summary(summary, parts)

    # One long table with all variants: the daily rows plus a "variant" column.
    daily = pd.concat(
        [table.assign(variant=name) for name, table in results.items()],
        ignore_index=True)
    daily.to_csv(OUTPUT_FOLDER / "model_v02_daily_table.csv",
                 index=False, sep=";", decimal=",")
    summary.to_csv(OUTPUT_FOLDER / "model_v02_summary.csv", sep=";", decimal=",")

    make_chart(results, parts, OUTPUT_FOLDER / "model_v02_variants_chart.png")
    print("\nSaved: model_v02_daily_table.csv, model_v02_summary.csv, "
          "model_v02_variants_chart.png")
