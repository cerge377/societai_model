"""
the socieTAI – Figures for the essay (based on model version 0.3)
==================================================================

Three illustrative charts, one per essay point:
    1. More than the sum: the damage of each dependency alone vs. both together
    2. Alternatives must be usable in time: damage vs. switching share,
       for different switching times
    3. The cost of switching off: what a hard shutdown costs compared with
       keeping the faulty AI system running, depending on fallback capacity

All values are PLACEHOLDERS. The charts illustrate mechanisms, not estimates.
"""

import importlib.util
from pathlib import Path

import numpy as np
import pandas as pd
import matplotlib.pyplot as plt

# Load model version 0.3 (its functions and input files)
HERE = Path(__file__).parent
spec = importlib.util.spec_from_file_location("model", HERE / "silent_failure_model_v03.py")
m = importlib.util.module_from_spec(spec)
spec.loader.exec_module(m)

OUT = HERE.parent / "results" / "essay"
PLUM, DARK_GREY, LIGHT_GREY, MID_GREY = m.PLUM, m.DARK_GREY, m.LIGHT_GREY, m.MID_GREY
NOTE = "Illustrative run of the socieTAI model (v0.3), placeholder values: shows the mechanism, not the size of real damage."


# -----------------------------------------------------------------------------
# Figure 1: more than the sum
# -----------------------------------------------------------------------------

def figure_1():
    parts = m.decompose(m.run_all_variants())
    breadth, depth, total = parts["breadth"], parts["depth"], parts["price"]
    m.setup_fonts()
    fig, ax = plt.subplots(figsize=(10, 6.4))
    fig.subplots_adjust(top=0.74, bottom=0.17, left=0.10, right=0.96)

    x = [0, 1, 2.4, 3.6]
    # Bars 1-2: each dependency alone
    ax.bar(x[0], breadth, color=MID_GREY, width=0.7)
    ax.bar(x[1], depth, color=DARK_GREY, width=0.7)
    # Bar 3: the simple sum, stacked
    ax.bar(x[2], breadth, color=MID_GREY, width=0.7)
    ax.bar(x[2], depth, bottom=breadth, color=DARK_GREY, width=0.7)
    # Bar 4: both together, with the extra part in plum
    ax.bar(x[3], breadth + depth, color=LIGHT_GREY, width=0.7)
    ax.bar(x[3], total - breadth - depth, bottom=breadth + depth, color=PLUM, width=0.7)

    for xi, v in zip(x, [breadth, depth, breadth + depth, total]):
        ax.text(xi, v + total * 0.02, f"EUR {v:,.0f}", ha="center",
                color=DARK_GREY, fontsize=10)
    ax.text(x[3] + 0.42, breadth + depth + (total - breadth - depth) / 2,
            f"Extra damage\nfrom the\ncombination\nEUR {total - breadth - depth:,.0f}",
            color=PLUM, fontsize=9.5, va="center")
    ax.axvline(1.7, color=LIGHT_GREY, lw=0.8, ls=":")

    ax.set_xticks(x)
    ax.set_xticklabels(["Few providers\nalone", "Eroded skills\nalone",
                        "Sum of\nthe two", "Both\ntogether"],
                       color=DARK_GREY, fontsize=10)
    ax.set_xlim(-0.6, 4.7)
    ax.set_ylim(0, total * 1.12)
    ax.set_ylabel("Extra damage per farm compared with the best case (EUR)",
                  color=DARK_GREY, fontsize=10)
    m.style_axes(ax)
    m.add_header(fig, "ESSAY FIGURE 1  ·  JOINT STUDY",
                 "Together, the two dependencies cause more than the sum",
                 NOTE, left=0.10)
    fig.savefig(OUT / "essay_fig1_more_than_the_sum.png", dpi=200, facecolor="white")
    plt.close(fig)
    return breadth, depth, total


# -----------------------------------------------------------------------------
# Figure 2: alternatives must be usable in time
# -----------------------------------------------------------------------------

def figure_2():
    shares = np.round(np.arange(0, 1.0001, 0.05), 2)
    times = [(1, "after 1 day", PLUM, "-"), (3, "after 3 days", DARK_GREY, "--"),
             (7, "after 7 days", MID_GREY, "-."), (10, "after 10 days (no help before the repair)", LIGHT_GREY, ":")]
    m.setup_fonts()
    fig, ax = plt.subplots(figsize=(10, 6.4))
    fig.subplots_adjust(top=0.74, bottom=0.16, left=0.10, right=0.96)
    results = {}
    for t_s, label, color, ls in times:
        y = []
        for s in shares:
            p = m.make_parameters("few", "eroded")       # eroded skills throughout
            p["switch_share"], p["switch_time"] = s, t_s
            y.append(m.damage(p))
        results[t_s] = y
        ax.plot(shares, y, color=color, ls=ls, lw=2.4 if t_s == 1 else 1.9,
                label=f"Switching works {label}")
    ax.set_xlim(0, 1)
    ax.set_ylim(0, max(max(v) for v in results.values()) * 1.1)
    ax.set_xlabel("Share of the work that can move to another AI system (s)",
                  color=DARK_GREY, fontsize=10)
    ax.set_ylabel("Damage per farm (EUR)", color=DARK_GREY, fontsize=10)
    ax.legend(frameon=False, loc="lower left", labelcolor=DARK_GREY, fontsize=9.5)
    ax.yaxis.grid(True, color=LIGHT_GREY, alpha=0.3, lw=0.6)
    ax.set_axisbelow(True)
    m.style_axes(ax)
    m.add_header(fig, "ESSAY FIGURE 2  ·  INTEROPERABILITY",
                 "Alternatives only help if switching is fast",
                 NOTE + " Eroded skills throughout.", left=0.10)
    fig.savefig(OUT / "essay_fig2_switching_speed.png", dpi=200, facecolor="white")
    plt.close(fig)
    return shares, results


# -----------------------------------------------------------------------------
# Figure 3: the cost of switching off
# -----------------------------------------------------------------------------

def run_keep_running(p):
    """Same as the model, but after detection the dairy KEEPS using the faulty
    AI system (no shutdown) until it is repaired."""
    milk_in_tank, operability, total = p["start_tank"], 1.0, 0.0
    for day in range(m.SIM_DAYS):
        phase = m.ai_phase(day, p)
        if phase in ("silent", "detected"):
            operability = 1 - p["ai_share"] * p["error_rate"]
        else:
            operability = m.dairy_operability(day, phase, operability, p)
        _, milk_in_tank, discarded = m.farm_day(milk_in_tank, operability, phase, p)
        total += discarded * p["milk_price"]
    return total


def daily_operability(p, keep=False):
    ops, operability = [], 1.0
    for day in range(m.SIM_DAYS):
        phase = m.ai_phase(day, p)
        if keep and phase in ("silent", "detected"):
            operability = 1 - p["ai_share"] * p["error_rate"]
        else:
            operability = m.dairy_operability(day, phase, operability, p)
        ops.append(operability)
    return ops


def figure_3():
    m.setup_fonts()
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(13, 6.2))
    fig.subplots_adjust(top=0.74, bottom=0.15, left=0.07, right=0.97, wspace=0.25)

    # Left: daily operability for three choices
    days = np.arange(0, 25)
    p_eroded = m.make_parameters("few", "eroded")
    p_intact = m.make_parameters("few", "eroded")
    p_intact["fallback_capacity"] = p_intact["fallback_capacity_intact"]   # same detection day
    keep = daily_operability(p_eroded, keep=True)[:25]
    off_eroded = daily_operability(p_eroded)[:25]
    off_intact = daily_operability(p_intact)[:25]
    det, fix = p_eroded["detection_day"], p_eroded["detection_day"] + p_eroded["repair_duration"]
    ax1.axvspan(det - 0.5, fix - 0.5, color=LIGHT_GREY, alpha=0.18, lw=0)
    ax1.text((det + fix - 1) / 2, 1.03, "Failure known, repair under way",
             ha="center", color=MID_GREY, fontsize=9, style="italic")
    ax1.step(days, keep, where="mid", color=MID_GREY, ls="--", lw=1.8,
             label="Keep the faulty AI system running")
    ax1.step(days, off_intact, where="mid", color=DARK_GREY, lw=1.8,
             label="Switch off, intact skills (f = 0.8)")
    ax1.step(days, off_eroded, where="mid", color=PLUM, lw=2.4,
             label="Switch off, eroded skills (f = 0.3)")
    ax1.set_ylim(0, 1.1)
    ax1.set_xlim(-0.5, 24.5)
    ax1.set_xlabel("Days after the failure", color=DARK_GREY, fontsize=10)
    ax1.set_ylabel("Dairy operability (1 = normal)", color=DARK_GREY, fontsize=10)
    ax1.set_title("What switching off does to the dairy", loc="left",
                  color=LIGHT_GREY, fontsize=11.5, fontweight="bold")
    ax1.legend(frameon=False, loc="lower right", labelcolor=DARK_GREY, fontsize=9)
    m.style_axes(ax1)

    # Right: cost of switching off vs. fallback capacity
    fs = np.round(np.arange(0, 1.0001, 0.05), 2)
    cost = []
    for f in fs:
        p = m.make_parameters("few", "eroded")
        p["fallback_capacity"] = f
        cost.append(m.damage(p) - run_keep_running(p))
    cost = np.array(cost)
    ax2.axhline(0, color=DARK_GREY, lw=0.8)
    ax2.fill_between(fs, cost, 0, where=cost > 0, color=PLUM, alpha=0.18, lw=0,
                     interpolate=True)
    ax2.plot(fs, cost, color=PLUM, lw=2.4)
    # Where switching off stops being costly
    # (linear interpolation between the two grid points around zero)
    crossing = None
    for i in range(1, len(fs)):
        if cost[i - 1] > 0 >= cost[i]:
            crossing = fs[i - 1] + (fs[i] - fs[i - 1]) * cost[i - 1] / (cost[i - 1] - cost[i])
            break
    if crossing is not None:
        ax2.axvline(crossing, color=MID_GREY, ls=":", lw=1)
        ax2.text(crossing - 0.02, cost.max() * 0.85,
                 f"Only above f ≈ {crossing:.2f}\ndoes switching off\nstop costing extra",
                 color=MID_GREY, fontsize=9, style="italic", ha="right")
    ax2.text(0.02, cost.max() * 0.35, "Switching off\ncosts more than\nkeeping it running",
             color=PLUM, fontsize=9.5)
    ax2.set_xlim(0, 1)
    ax2.set_xlabel("Fallback capacity f (share of the work staff can do by hand)",
                   color=DARK_GREY, fontsize=10)
    ax2.set_ylabel("Extra damage from switching off, per farm (EUR)",
                   color=DARK_GREY, fontsize=10)
    ax2.set_title("The cost of switching off", loc="left",
                  color=LIGHT_GREY, fontsize=11.5, fontweight="bold")
    m.style_axes(ax2)

    m.add_header(fig, "ESSAY FIGURE 3  ·  THE OFF SWITCH",
                 "Without fallback skills, switching off a faulty AI system becomes costly",
                 NOTE + " Few providers; keeping the AI running assumes its errors stay as they are.")
    fig.savefig(OUT / "essay_fig3_cost_of_switching_off.png", dpi=200, facecolor="white")
    plt.close(fig)
    return fs, cost, crossing


if __name__ == "__main__":
    OUT.mkdir(parents=True, exist_ok=True)
    b, d, t = figure_1()
    print(f"Fig 1: breadth {b:,.0f}, depth {d:,.0f}, sum {b + d:,.0f}, together {t:,.0f}")
    shares, res = figure_2()
    for t_s, y in res.items():
        print(f"Fig 2: t_s={t_s:>2}: damage at s=0 {y[0]:,.0f}, s=0.5 {y[10]:,.0f}, s=1 {y[-1]:,.0f}")
    fs, cost, crossing = figure_3()
    print(f"Fig 3: cost of switching off at f=0.3: {cost[6]:,.0f}; at f=0.8: {cost[16]:,.0f}; crossing at f≈{crossing:.2f}")
