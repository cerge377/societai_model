"""
the socieTAI – Silent failure model, version 0.3
=================================================

Same model as version 0.2 (modules 1 to 3 and the four variants). New:

    1. INPUT FILES. All parameter values now come from two CSV files in the
       folder "inputs", not from the code:
         - inputs_germany.csv   country-specific values: farm structure, buffers,
                                AI share, and the EXPECTED levels of skills and
                                providers around 2029 (these define the main scenario)
         - scenario.csv         the failure itself, and the COUNTERFACTUAL levels
                                "intact skills" and "many providers" used for comparison
       A US version only needs an inputs_us.csv (change COUNTRY_FILE below).

    2. FIX DAY. The AI system is now repaired a fixed number of days AFTER
       detection (repair_duration), not on a fixed calendar day. In versions
       0.1 and 0.2, a later detection shortened the repair period, so it
       wrongly reduced the damage.

    3. STARTING TANK. The milk tank no longer starts empty but at an average
       level over a normal collection cycle (parameter start_tank_days).

    4. SENSITIVITY ANALYSIS, in two parts:
         - screening:  each parameter is set to its min and its max, one at a
                       time, and we see how much the damage and the interaction move
         - f x s grid: fallback capacity f and switching share s are varied
                       together, to show where the interaction appears

All values are PLACEHOLDERS, and so are the min/max ranges.

How to run:   python silent_failure_model_v03.py
Requires:     pandas, numpy and matplotlib
"""

import logging
from pathlib import Path

import numpy as np
import pandas as pd
import matplotlib.pyplot as plt
from matplotlib.colors import LinearSegmentedColormap


# =============================================================================
# STEP 1: READ THE INPUT FILES
# =============================================================================

SIM_DAYS = 90
MODEL_FOLDER = Path(__file__).parent
INPUT_FOLDER = MODEL_FOLDER.parent / "inputs"
OUTPUT_FOLDER = MODEL_FOLDER.parent / "results" / "v03"

COUNTRY_FILE = "inputs_germany.csv"      # for the US: "inputs_us.csv"
SCENARIO_FILE = "scenario.csv"


def load_inputs():
    """Read both input files into one table (one row per parameter)."""
    country = pd.read_csv(INPUT_FOLDER / COUNTRY_FILE, sep=";")
    scenario = pd.read_csv(INPUT_FOLDER / SCENARIO_FILE, sep=";")
    country["file"] = COUNTRY_FILE
    scenario["file"] = SCENARIO_FILE
    return pd.concat([country, scenario], ignore_index=True).set_index("parameter")


INPUTS = load_inputs()

# BASE: the "value" column as a dictionary, e.g. BASE["ai_share"] = 0.7.
# This is the same kind of parameter basket as in version 0.2, but filled
# from the files instead of being typed into the code.
BASE = INPUTS["value"].to_dict()


# =============================================================================
# STEP 2: THE FOUR VARIANTS
# The main scenario uses the country's expected levels (from the country file).
# The comparison cases replace them with the counterfactual values from the
# scenario file.
# =============================================================================

VARIANTS = {
    "Main scenario":       {"providers": "few",  "skills": "eroded"},
    "Diverse providers":   {"providers": "many", "skills": "eroded"},
    "Practiced fallbacks": {"providers": "few",  "skills": "intact"},
    "Reference":           {"providers": "many", "skills": "intact"},
}


def make_parameters(providers, skills, base=None):
    """Build the full parameter basket for one variant.

    "eroded" and "few" keep the country's expected levels; "intact" and
    "many" swap in the counterfactual values.
    """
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
# STEPS 3-5: MODULES 1 TO 3
# Unchanged from version 0.2.
# =============================================================================

def ai_phase(day, p):
    """Module 1: the phase the AI system is in on a given day."""
    if day < p["detection_day"]:
        return "silent"
    elif day < p["detection_day"] + p["repair_duration"]:   # NEW: the repair
        # only starts once the failure has been detected
        return "detected"
    else:
        return "fixed"


def dairy_operability(day, phase, operability_yesterday, p):
    """Module 2: the dairy's operability (between 0 and 1)."""
    if phase == "silent":
        return 1 - p["ai_share"] * p["error_rate"]

    if phase == "detected":
        days_since_detection = day - p["detection_day"]
        ramp = min(1, (days_since_detection + 1) / p["fallback_ramp_up"])
        fallback = p["fallback_capacity"] * ramp
        switched = p["switch_share"] if days_since_detection >= p["switch_time"] else 0
        covered = min(1, fallback + switched)
        return 1 - p["ai_share"] * (1 - covered)

    return operability_yesterday + p["recovery_speed"] * (1 - operability_yesterday)


def farm_day(milk_in_tank, operability, phase, p):
    """Module 3: one day on the average farm. Returns collected, stored, discarded (kg)."""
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
# Same loop as before. Only change: the tank starts at p["start_tank"].
# =============================================================================

def run_model(p):
    """Run the model for SIM_DAYS days with parameters p; return the daily table."""
    rows = []
    milk_in_tank = p["start_tank"]          # NEW: not empty any more
    operability = 1.0

    for day in range(SIM_DAYS):
        phase = ai_phase(day, p)
        operability = dairy_operability(day, phase, operability, p)
        collected, stored, discarded = farm_day(milk_in_tank, operability, phase, p)
        milk_in_tank = stored
        rows.append({
            "day": day,
            "ai_phase": phase,
            "dairy_operability": round(operability, 3),
            "milk_collected_kg": round(collected, 1),
            "milk_stored_kg": round(stored, 1),
            "milk_discarded_kg": round(discarded, 1),
            "discarded_value_eur": round(discarded * p["milk_price"], 2),
        })
    return pd.DataFrame(rows)


def damage(p):
    """Total damage of one run: value of discarded milk per farm (EUR)."""
    return run_model(p)["discarded_value_eur"].sum()


def run_all_variants(base=None):
    """Run the four variants. Returns a dictionary: name -> daily table."""
    return {name: run_model(make_parameters(s["providers"], s["skills"], base))
            for name, s in VARIANTS.items()}


def decompose(results):
    """Price of dependency, breadth, depth and interaction (EUR per farm),
    measured from the reference case, as in version 0.2."""
    d = {name: table["discarded_value_eur"].sum() for name, table in results.items()}
    price = d["Main scenario"] - d["Reference"]
    breadth = d["Practiced fallbacks"] - d["Reference"]
    depth = d["Diverse providers"] - d["Reference"]
    return {
        "damage": d,
        "price": price,
        "breadth": breadth,
        "depth": depth,
        "interaction": price - breadth - depth,
    }


# =============================================================================
# STEP 7: SENSITIVITY ANALYSIS, PART 1 – SCREENING ("one at a time")
# For each parameter with a min and a max: set it to its min (everything else
# at its normal value), run all four variants, then the same with its max.
# This shows which parameters move the results at all. It does NOT show how
# parameters interact with each other; that is what Monte Carlo will do later.
# =============================================================================

def screening():
    """Return one row per parameter: results at its min and at its max."""
    baseline = decompose(run_all_variants())
    rows = []
    for name, row in INPUTS.iterrows():
        if pd.isna(row["min"]) or pd.isna(row["max"]):
            continue                         # no range given: not varied
        result = {"parameter": name, "symbol": row["symbol"], "label": row["label"],
                  "description": row["description"],
                  "min": row["min"], "value": row["value"], "max": row["max"]}
        for end in ("min", "max"):
            base = dict(BASE)
            base[name] = row[end]           # change ONE parameter
            res = decompose(run_all_variants(base))
            result[f"main_damage_at_{end}"] = res["damage"]["Main scenario"]
            result[f"interaction_at_{end}"] = res["interaction"]
        rows.append(result)
    table = pd.DataFrame(rows)
    table["main_damage_swing"] = (table["main_damage_at_max"]
                                  - table["main_damage_at_min"]).abs()
    table["interaction_swing"] = (table["interaction_at_max"]
                                  - table["interaction_at_min"]).abs()
    return table.sort_values("main_damage_swing", ascending=False), baseline


# =============================================================================
# STEP 8: SENSITIVITY ANALYSIS, PART 2 – THE f x s GRID
# Fallback capacity f and switching share s are varied together, from 0 to 1.
# Everything else stays at the main scenario's values (e.g. detection on day 4).
# The grid is run twice: with switching after 7 days (few providers) and after
# 3 days (many providers), because how FAST switching works matters as much
# as how much can be switched.
# =============================================================================

GRID_STEPS = np.round(np.arange(0, 1.0001, 0.05), 2)     # 0, 0.05, ..., 1


def grid_f_s(switch_time):
    """Return a table of damage (EUR per farm): rows = s, columns = f."""
    grid = pd.DataFrame(index=GRID_STEPS, columns=GRID_STEPS, dtype=float)
    for f in GRID_STEPS:
        for s in GRID_STEPS:
            p = make_parameters("few", "eroded")
            p["fallback_capacity"] = f
            p["switch_share"] = s
            p["switch_time"] = switch_time
            grid.loc[s, f] = damage(p)
    grid.index.name = "switch_share_s"
    grid.columns.name = "fallback_capacity_f"
    return grid


# =============================================================================
# STEP 9: CHARTS (socieTAI corporate design)
# =============================================================================

PLUM, DARK_GREY, LIGHT_GREY, MID_GREY = "#741B47", "#434343", "#999999", "#888888"


def setup_fonts():
    plt.rcParams["font.family"] = "sans-serif"
    plt.rcParams["font.sans-serif"] = ["Century Gothic", "Avenir", "Futura",
                                       "Arial", "DejaVu Sans"]
    logging.getLogger("matplotlib.font_manager").setLevel(logging.ERROR)


def style_axes(ax):
    for side in ("top", "right"):
        ax.spines[side].set_visible(False)
    for side in ("left", "bottom"):
        ax.spines[side].set_color(LIGHT_GREY)
    ax.tick_params(colors=MID_GREY, labelsize=9)


def add_header(fig, label, title, note, left=0.07):
    header = fig.text(left, 0.955, "the socieTAI", color=PLUM, fontsize=9)
    fig.canvas.draw()
    end_x = fig.transFigure.inverted().transform(
        (header.get_window_extent().x1, 0))[0]
    fig.text(end_x, 0.955, " – an independent research project on societal preparedness",
             color=LIGHT_GREY, fontsize=9)
    fig.text(left, 0.905, label, color=PLUM, fontsize=9)
    fig.text(left, 0.86, title, color=LIGHT_GREY, fontsize=15, fontweight="bold")
    fig.text(left, 0.025, note, color=MID_GREY, fontsize=9, style="italic")


def tornado_chart(table, baseline, path, top_n=10):
    """Two panels: how much each parameter moves main-scenario damage and the
    interaction, when set to its min (grey) or its max (plum)."""
    setup_fonts()
    data = table.head(top_n).iloc[::-1]          # largest swing at the top
    labels = [r.label + (f"  ({r.symbol})" if isinstance(r.symbol, str) else "")
              for r in data.itertuples()]

    fig, axes = plt.subplots(1, 2, figsize=(13, 7), sharey=True)
    fig.subplots_adjust(top=0.78, bottom=0.13, left=0.24, right=0.97, wspace=0.08)

    panels = [("main_damage", baseline["damage"]["Main scenario"],
               "Main scenario: damage per farm (EUR)"),
              ("interaction", baseline["interaction"],
               "Interaction (both dependencies together, EUR)")]
    y = np.arange(len(data))
    for ax, (key, base_value, title) in zip(axes, panels):
        low = data[f"{key}_at_min"].to_numpy()
        high = data[f"{key}_at_max"].to_numpy()
        # Each bar starts at the baseline and runs to the result at min or max.
        ax.barh(y + 0.19, low - base_value, left=base_value, height=0.36,
                color=LIGHT_GREY, label="Parameter at its min")
        ax.barh(y - 0.19, high - base_value, left=base_value, height=0.36,
                color=PLUM, label="Parameter at its max")
        ax.axvline(base_value, color=DARK_GREY, lw=1)
        ax.set_title(title, loc="left", color=LIGHT_GREY, fontsize=11.5,
                     fontweight="bold")
        ax.set_xlim(left=0)
        ax.xaxis.grid(True, color=LIGHT_GREY, alpha=0.3, lw=0.6)
        ax.set_axisbelow(True)
        style_axes(ax)
    axes[0].set_yticks(y)
    axes[0].set_yticklabels(labels, color=DARK_GREY, fontsize=9)
    axes[0].legend(frameon=False, loc="lower right", labelcolor=DARK_GREY, fontsize=9)

    add_header(fig, "MODEL VERSION 0.3  ·  SENSITIVITY SCREENING",
               "Which parameters move the results?",
               "One parameter at a time, between its min and max; all others at their "
               "normal values. Dark line = normal values. Placeholder values and ranges.",
               left=0.07)
    fig.savefig(path, dpi=200, facecolor="white")
    plt.close(fig)


def heatmap_chart(grids, path):
    """Damage over the f x s grid, one panel per switching time, with the
    four variants marked in the panel that matches their switching time."""
    setup_fonts()
    cmap = LinearSegmentedColormap.from_list("plum", ["#FFFFFF", "#E8D3DE", PLUM, "#3A0D24"])
    fig, axes = plt.subplots(1, 2, figsize=(14, 7.6), sharey=True)
    fig.subplots_adjust(top=0.76, bottom=0.13, left=0.07, right=0.90, wspace=0.08)
    vmax = max(np.nanmax(g.to_numpy(dtype=float)) for g, _, _ in grids)
    step = GRID_STEPS[1] - GRID_STEPS[0]
    extent = [-step / 2, 1 + step / 2, -step / 2, 1 + step / 2]

    for ax, (grid, title, points) in zip(axes, grids):
        values = grid.to_numpy(dtype=float)
        img = ax.imshow(values, origin="lower", extent=extent, cmap=cmap,
                        vmin=0, vmax=vmax, aspect="auto")
        # Contour lines: lines of equal damage (like isoquants).
        cs = ax.contour(GRID_STEPS, GRID_STEPS, values, levels=[250, 1000, 2500],
                        colors=DARK_GREY, linewidths=0.8)
        ax.clabel(cs, fmt=lambda v: f"EUR {v:,.0f}", fontsize=8, colors=DARK_GREY)
        # f + s = 1: above this line, fallback and switching together cover all work.
        ax.plot([0, 1], [1, 0], color=MID_GREY, ls="--", lw=1)
        ax.text(0.08, 0.95, "f + s = 1", color=MID_GREY, fontsize=9, style="italic")
        for name, (f, s) in points.items():
            ax.scatter(f, s, s=70, color="white", edgecolor=DARK_GREY, lw=1.5, zorder=3)
            ax.annotate(name, (f, s), xytext=(8, 6), textcoords="offset points",
                        fontsize=9, color=DARK_GREY,
                        bbox=dict(boxstyle="round,pad=0.2", fc="white", ec="none", alpha=0.85))
        ax.set_xlim(-step / 2, 1 + step / 2)
        ax.set_ylim(-step / 2, 1 + step / 2)
        ax.set_title(title, loc="left", color=LIGHT_GREY, fontsize=11.5, fontweight="bold")
        ax.set_xlabel("Fallback capacity f (share done by hand)", color=DARK_GREY, fontsize=10)
        style_axes(ax)
    axes[0].set_ylabel("Switching share s (share moved to another AI system)",
                       color=DARK_GREY, fontsize=10)

    cax = fig.add_axes([0.915, 0.13, 0.015, 0.63])
    bar = fig.colorbar(img, cax=cax)
    bar.set_label("Value of discarded milk per farm (EUR)", color=DARK_GREY, fontsize=9)
    bar.ax.tick_params(colors=MID_GREY, labelsize=8)
    bar.outline.set_visible(False)

    add_header(fig, "MODEL VERSION 0.3  ·  f × s GRID",
               "Where does the damage appear?",
               "Detection on day 4 throughout; variants with intact skills detect on day 1, "
               "so their own damage is lower than their cell. Placeholder values.")
    fig.savefig(path, dpi=200, facecolor="white")
    plt.close(fig)


# =============================================================================
# STEP 10: RUN EVERYTHING
# =============================================================================

if __name__ == "__main__":
    OUTPUT_FOLDER.mkdir(parents=True, exist_ok=True)
    pd.set_option("display.width", 160)

    # The four variants, as in version 0.2
    results = run_all_variants()
    parts = decompose(results)
    print(f"Inputs: {COUNTRY_FILE} + {SCENARIO_FILE}\n")
    print("Damage per variant (EUR per farm):")
    for name, value in parts["damage"].items():
        print(f"  {name:<22}{value:>8,.0f}")
    print(f"\n  Breadth effect        {parts['breadth']:>8,.0f}")
    print(f"  Depth effect          {parts['depth']:>8,.0f}")
    print(f"  Interaction           {parts['interaction']:>8,.0f}")
    print(f"  Price of dependency   {parts['price']:>8,.0f}")

    daily = pd.concat([t.assign(variant=n) for n, t in results.items()],
                      ignore_index=True)
    daily.to_csv(OUTPUT_FOLDER / "model_v03_daily_table.csv",
                 index=False, sep=";", decimal=",")

    # Sensitivity, part 1: screening
    table, baseline = screening()
    table.to_csv(OUTPUT_FOLDER / "model_v03_screening.csv",
                 index=False, sep=";", decimal=",")
    print("\nScreening (sorted by effect on main-scenario damage):")
    print(table[["parameter", "symbol", "min", "value", "max",
                 "main_damage_at_min", "main_damage_at_max",
                 "interaction_at_min", "interaction_at_max"]].round(0).to_string(index=False))
    tornado_chart(table, baseline, OUTPUT_FOLDER / "model_v03_screening_chart.png")

    # Sensitivity, part 2: f x s grid
    f_eroded, f_intact = BASE["fallback_capacity"], BASE["fallback_capacity_intact"]
    slow = grid_f_s(BASE["switch_time"])          # few providers: switching is slow
    fast = grid_f_s(BASE["switch_time_many"])     # many providers: switching is fast
    slow.to_csv(OUTPUT_FOLDER / "model_v03_grid_slow_switching.csv", sep=";", decimal=",")
    fast.to_csv(OUTPUT_FOLDER / "model_v03_grid_fast_switching.csv", sep=";", decimal=",")
    heatmap_chart([
        (slow, f"Few providers: switching after {BASE['switch_time']:.0f} days",
         {"Main scenario": (f_eroded, BASE["switch_share"]),
          "Practiced fallbacks": (f_intact, BASE["switch_share"])}),
        (fast, f"Many providers: switching after {BASE['switch_time_many']:.0f} days",
         {"Diverse providers": (f_eroded, BASE["switch_share_many"]),
          "Reference": (f_intact, BASE["switch_share_many"])}),
    ], OUTPUT_FOLDER / "model_v03_grid_chart.png")

    print(f"\nSaved results to {OUTPUT_FOLDER}")
