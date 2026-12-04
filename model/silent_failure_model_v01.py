"""
the socieTAI – Silent failure model, version 0.1
=================================================

A minimal first version of the economic model described in chapter 5 of the
SocieTAI Scenario Brief (v2). It contains:

    Module 1   Silent failure and detection of the AI system
    Module 2   One chokepoint institution: the dairy
    Module 3   One average dairy farm (milk only: collected, stored, discarded)

The model runs day by day for 90 days. All parameter values are PLACEHOLDERS,
taken from the main scenario in chapters 4 and 5 (few providers, eroded skills).

Output (saved next to this script):
    - a daily table:  model_v01_daily_table.csv
    - a chart:        model_v01_milk_chart.png

How to run:   python silent_failure_model_v01.py
Requires:     pandas and matplotlib   (pip install pandas matplotlib)
"""

import logging
from pathlib import Path

import pandas as pd
import matplotlib.pyplot as plt


# =============================================================================
# STEP 1: PARAMETERS
# All numbers the model uses are set here, in one place, so they are easy to
# find and change. Later, each of them becomes a range for the Monte Carlo runs.
# =============================================================================

SIM_DAYS = 90                # number of simulated days (day 0 = failure day)

# --- Module 1: the silent failure ------------------------------------------
ERROR_RATE = 0.2             # e   share of the AI's planning output that is wrong
DETECTION_DAY = 4            # t_d day on which the failure is recognized
FIX_DAY = 14                 # T   day on which the AI system is repaired

# --- Module 2: the dairy (one chokepoint) ----------------------------------
AI_SHARE = 0.7               # a   share of the dairy's critical planning that runs on the AI
FALLBACK_CAPACITY = 0.3      # f   share of that work staff can do by hand (eroded skills)
FALLBACK_RAMP_UP = 3         # r   days until manual fallback reaches full capacity
SWITCH_SHARE = 0.1           # s   share of the work that can move to another AI system
SWITCH_TIME = 7              # t_s days after detection until switching works
RECOVERY_SPEED = 0.3         # k   share of the remaining gap closed per day after the fix
SPARE_CAPACITY = 0.2         # extra truck capacity (20 %) to clear backlogs once
                             # planning works again

# --- Module 3: the average dairy farm --------------------------------------
REGION_FARMS = 3_800         # dairy farms in the region (chapter 4)
MILK_PER_DAY = 1_500         # kg per farm and day (about 5,700 t / 3,800 farms)
TANK_DAYS = 2                # the milk tank holds about two days of milk
TANK_CAPACITY = TANK_DAYS * MILK_PER_DAY   # kg
MILK_PRICE = 0.50            # EUR per kg, placeholder farm-gate price

# --- Output -----------------------------------------------------------------
CHART_LAST_DAY = 30          # the chart shows days 0 to 30, where the action is;
                             # set to SIM_DAYS - 1 to show all 90 days
OUTPUT_FOLDER = Path(__file__).parent


# =============================================================================
# STEP 2: MODULE 1 – SILENT FAILURE AND DETECTION
# Each day, the AI system is in one of three phases:
#   "silent"    it produces wrong results, but nobody has noticed yet
#   "detected"  the failure is recognized; institutions stop using the AI
#   "fixed"     the AI system has been repaired
# =============================================================================

def ai_phase(day):
    """Return the phase the AI system is in on a given day."""
    if day < DETECTION_DAY:
        return "silent"
    elif day < FIX_DAY:
        return "detected"
    else:
        return "fixed"


# =============================================================================
# STEP 3: MODULE 2 – THE DAIRY'S OPERABILITY
# Operability = share of its normal output the dairy can still deliver
# (1 = normal, 0 = nothing). Here, its output is planned milk collection.
# =============================================================================

def dairy_operability(day, phase, operability_yesterday):
    """Return the dairy's operability (between 0 and 1) on a given day."""

    if phase == "silent":
        # The dairy still uses the AI. Of the work that runs on the AI (a),
        # a share e is planned wrongly, e.g. farms left out of the route.
        # Formula from chapter 5: operability = 1 - a * e
        return 1 - AI_SHARE * ERROR_RATE

    if phase == "detected":
        # The dairy has stopped using the AI. The AI-dependent work (a) must
        # now be covered by hand (fallback) or by another system (switching).
        days_since_detection = day - DETECTION_DAY

        # Manual fallback builds up step by step over r days, up to f.
        # Example with r = 3: one third of f on day 1, two thirds on day 2, ...
        ramp = min(1, (days_since_detection + 1) / FALLBACK_RAMP_UP)
        fallback = FALLBACK_CAPACITY * ramp

        # Switching to another AI system becomes available after t_s days.
        if days_since_detection >= SWITCH_TIME:
            switched = SWITCH_SHARE
        else:
            switched = 0

        # Share of the AI-dependent work that is covered (at most 100 %).
        covered = min(1, fallback + switched)

        # Formula from chapter 5: operability = 1 - a * (1 - covered)
        return 1 - AI_SHARE * (1 - covered)

    # phase == "fixed": the dairy goes back to normal gradually. Each day,
    # it closes a share k of the gap that remains between yesterday's
    # operability and full operability (1).
    return operability_yesterday + RECOVERY_SPEED * (1 - operability_yesterday)


# =============================================================================
# STEP 4: MODULE 3 – THE AVERAGE DAIRY FARM
# Each day: the cows produce milk, the dairy collects what it can, the rest
# stays in the tank, and whatever does not fit into the tank is discarded.
# =============================================================================

def farm_day(milk_in_tank, operability, phase):
    """Simulate one day on the farm.

    Returns the milk collected, stored at the end of the day, and discarded (kg).
    """
    # Milk waiting at the farm: what was left in the tank plus today's milk.
    milk_available = milk_in_tank + MILK_PER_DAY

    # How much the dairy can collect today. Normally, one day's milk.
    # Operability scales this down. Only once the AI is fixed can the dairy
    # use spare truck capacity to clear backlogs; before that, the planning
    # (not the trucks) is the bottleneck.
    if phase == "fixed":
        collection_capacity = operability * MILK_PER_DAY * (1 + SPARE_CAPACITY)
    else:
        collection_capacity = operability * MILK_PER_DAY

    # The dairy cannot collect more milk than there is.
    collected = min(milk_available, collection_capacity)

    # What is not collected stays on the farm...
    milk_left = milk_available - collected

    # ...but only as much as fits into the tank. The rest is discarded.
    discarded = max(0, milk_left - TANK_CAPACITY)
    stored = milk_left - discarded

    return collected, stored, discarded


# =============================================================================
# STEP 5: THE DAILY SIMULATION
# Loop over all days. Each day, the three modules are run in order, and the
# results are written into one row of the table.
# =============================================================================

def run_model():
    """Run the model for SIM_DAYS days and return the daily table."""
    rows = []
    milk_in_tank = 0.0       # the tank is empty before the failure
    operability = 1.0        # the dairy works normally before the failure

    for day in range(SIM_DAYS):
        phase = ai_phase(day)                                       # module 1
        operability = dairy_operability(day, phase, operability)    # module 2
        collected, stored, discarded = farm_day(milk_in_tank,       # module 3
                                                operability, phase)
        milk_in_tank = stored    # tonight's tank level is tomorrow's start

        rows.append({
            "day": day,
            "ai_phase": phase,
            "dairy_operability": round(operability, 3),
            "milk_produced_kg": MILK_PER_DAY,
            "milk_collected_kg": round(collected, 1),
            "milk_stored_kg": round(stored, 1),
            "milk_discarded_kg": round(discarded, 1),
            "discarded_value_eur": round(discarded * MILK_PRICE, 2),
        })

    table = pd.DataFrame(rows)
    table["discarded_cumulative_kg"] = table["milk_discarded_kg"].cumsum()
    return table


# =============================================================================
# STEP 6: SUMMARY
# A few key numbers, per farm and scaled up to the region.
# =============================================================================

def print_summary(table):
    produced = table["milk_produced_kg"].sum()
    discarded = table["milk_discarded_kg"].sum()
    value = table["discarded_value_eur"].sum()
    discard_days = table.loc[table["milk_discarded_kg"] > 0, "day"]
    first_discard = discard_days.min() if len(discard_days) else "none"

    print("\nSummary over", SIM_DAYS, "days (placeholder parameters)")
    print("-" * 55)
    print(f"Milk produced per farm:           {produced:>12,.0f} kg")
    print(f"Milk discarded per farm:          {discarded:>12,.0f} kg"
          f"  (= {discarded / MILK_PER_DAY:.1f} days of production)")
    print(f"Value of discarded milk per farm: {value:>12,.0f} EUR")
    print(f"Scaled to {REGION_FARMS:,} farms:             {value * REGION_FARMS:>12,.0f} EUR")
    print(f"First day with discarded milk:    {first_discard:>12}")
    print(f"Highest tank level:               {table['milk_stored_kg'].max():>12,.0f} kg"
          f"  (capacity {TANK_CAPACITY:,} kg)")


# =============================================================================
# STEP 7: THE CHART (socieTAI corporate design)
# Plum for the main element, greys for everything else. Most of this function
# is styling; the actual plotting is only a few lines.
# =============================================================================

PLUM, DARK_GREY, LIGHT_GREY, MID_GREY = "#741B47", "#434343", "#999999", "#888888"


def make_chart(table, path):
    # One typeface throughout, with fallbacks if Century Gothic is missing.
    plt.rcParams["font.family"] = "sans-serif"
    plt.rcParams["font.sans-serif"] = ["Century Gothic", "Avenir", "Futura",
                                       "Arial", "DejaVu Sans"]
    logging.getLogger("matplotlib.font_manager").setLevel(logging.ERROR)

    data = table[table["day"] <= CHART_LAST_DAY]
    days = data["day"]

    # Two panels: dairy operability on top, milk on the farm below.
    fig, (ax_op, ax_milk) = plt.subplots(
        2, 1, figsize=(10, 7.5), sharex=True,
        gridspec_kw={"height_ratios": [1, 2.2]})
    fig.subplots_adjust(top=0.82, bottom=0.11, left=0.10, right=0.97, hspace=0.18)

    # Grey background bands for the three phases of the AI system.
    for ax in (ax_op, ax_milk):
        ax.axvspan(-0.5, DETECTION_DAY - 0.5, color=LIGHT_GREY, alpha=0.10, lw=0)
        ax.axvspan(DETECTION_DAY - 0.5, FIX_DAY - 0.5, color=LIGHT_GREY, alpha=0.22, lw=0)
    phase_labels = [((DETECTION_DAY - 1) / 2, "Silent failure"),
                    ((DETECTION_DAY + FIX_DAY - 1) / 2, "Detected: manual planning"),
                    (FIX_DAY + 2, "AI fixed, recovery")]
    for x, label in phase_labels:
        ax_op.text(x, 1.12, label, ha="center" if x < FIX_DAY else "left",
                   fontsize=9, style="italic", color=MID_GREY)

    # Top panel: dairy operability (the main element here, in plum).
    ax_op.plot(days, data["dairy_operability"], color=PLUM, lw=2.2)
    ax_op.set_ylim(0, 1.25)
    ax_op.set_yticks([0, 0.5, 1])
    ax_op.set_ylabel("Dairy\noperability", color=DARK_GREY, fontsize=10)

    # Bottom panel: discarded milk (main element, plum bars), collected and stored (greys).
    ax_milk.bar(days, data["milk_discarded_kg"], width=0.7, color=PLUM,
                label="Discarded")
    ax_milk.plot(days, data["milk_collected_kg"], color=DARK_GREY, lw=2,
                 label="Collected")
    ax_milk.plot(days, data["milk_stored_kg"], color=MID_GREY, lw=2, ls="--",
                 label="Stored in tank (end of day)")
    ax_milk.axhline(TANK_CAPACITY, color=LIGHT_GREY, lw=1, ls=":")
    ax_milk.text(CHART_LAST_DAY, TANK_CAPACITY + 60, "Tank capacity", ha="right",
                 fontsize=9, style="italic", color=MID_GREY)
    ax_milk.set_ylim(0, TANK_CAPACITY * 1.2)
    ax_milk.set_ylabel("Milk per farm (kg)", color=DARK_GREY, fontsize=10)
    ax_milk.set_xlabel("Days after the failure", color=DARK_GREY, fontsize=10)
    ax_milk.legend(frameon=False, loc="upper right", bbox_to_anchor=(1, 0.80),
                   labelcolor=DARK_GREY, fontsize=9)

    # Thin light grey axes, no box.
    for ax in (ax_op, ax_milk):
        for side in ("top", "right"):
            ax.spines[side].set_visible(False)
        for side in ("left", "bottom"):
            ax.spines[side].set_color(LIGHT_GREY)
        ax.tick_params(colors=MID_GREY, labelsize=9)
    ax_milk.set_xlim(-0.7, CHART_LAST_DAY + 0.7)

    # Page header: "the socieTAI" in plum, the rest in light grey.
    header = fig.text(0.10, 0.965, "the socieTAI", color=PLUM, fontsize=9)
    fig.canvas.draw()   # needed to measure where the plum text ends
    end_x = fig.transFigure.inverted().transform(
        (header.get_window_extent().x1, 0))[0]
    fig.text(end_x, 0.965, " – an independent research project on societal preparedness",
             color=LIGHT_GREY, fontsize=9)

    # Section label (plum, caps), heading (bold, light grey), note (italic, mid grey).
    fig.text(0.10, 0.92, "MODEL VERSION 0.1  ·  MODULES 1 TO 3", color=PLUM, fontsize=9)
    fig.text(0.10, 0.88, "Silent AI failure: milk on an average dairy farm",
             color=LIGHT_GREY, fontsize=15, fontweight="bold")
    fig.text(0.10, 0.025, "Placeholder parameters from the main scenario "
             "(few providers, eroded skills). Illustrative only, not a forecast.",
             color=MID_GREY, fontsize=9, style="italic")

    fig.savefig(path, dpi=200, facecolor="white")
    plt.close(fig)


# =============================================================================
# STEP 8: RUN EVERYTHING
# =============================================================================

if __name__ == "__main__":
    table = run_model()

    # Show the first 25 days in the console (the rest is back to normal).
    pd.set_option("display.width", 140)
    print(table.head(25).to_string(index=False))
    print_summary(table)

    # Save the full table. Semicolons and decimal commas open cleanly in a
    # German-language Excel; use sep="," and decimal="." for English Excel.
    csv_path = OUTPUT_FOLDER / "model_v01_daily_table.csv"
    table.to_csv(csv_path, index=False, sep=";", decimal=",")

    chart_path = OUTPUT_FOLDER / "model_v01_milk_chart.png"
    make_chart(table, chart_path)
    print(f"\nSaved: {csv_path.name} and {chart_path.name}")
