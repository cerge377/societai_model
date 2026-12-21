"""
the socieTAI – Analyses for model version 0.5
==============================================

1. Tolerated deterioration against fallback capacity, for several levels of
   harm per error (main figure, left panel), and the days a growing error
   rate needs to reach it (right panel).
2. Detection re-test: how much the detection delay moves the damage, with
   and without harm from wrong output.
3. Default results for the four variants and the three responses.

Results in results/v05.
"""

import importlib.util
import logging
from pathlib import Path

import numpy as np
import pandas as pd
import matplotlib.pyplot as plt

HERE = Path(__file__).parent
spec = importlib.util.spec_from_file_location("m", HERE / "silent_failure_model_v05.py")
m = importlib.util.module_from_spec(spec)
spec.loader.exec_module(m)
OUT = m.OUTPUT_FOLDER

PLUM, DARK, MID, LIGHT = "#741B47", "#434343", "#888888", "#999999"
F_GRID = np.round(np.linspace(0, 1, 21), 2)
HARM_LEVELS = [0, 1, 3]
G_GRID = np.round(np.linspace(0.01, 0.20, 20), 3)


def save(df, name):
    df.to_csv(OUT / name, index=False, sep=";", decimal=",")


# -----------------------------------------------------------------------------
# 1. Threshold curve
# -----------------------------------------------------------------------------

def threshold_curve():
    rows = []
    for h in HARM_LEVELS:
        for f in F_GRID:
            p = m.make_parameters("few", "eroded")
            p["fallback_capacity"], p["harm_per_error"] = f, h
            rows.append({"harm_per_error": h, "f": f,
                         "threshold_vs_keep": m.threshold_simulated(p, "keep"),
                         "threshold_vs_check": m.threshold_simulated(p, "best"),
                         "threshold_analytic": m.threshold_analytic(p)})
    return pd.DataFrame(rows)


def days_curve(curve, h=1):
    rows = []
    e0 = m.BASE["error_rate"]
    for label, f in (("eroded", m.BASE["fallback_capacity"]),
                     ("intact", m.BASE["fallback_capacity_intact"])):
        thr = curve[(curve.harm_per_error == h) & (np.isclose(curve.f, f))]["threshold_vs_keep"].iloc[0]
        for g in G_GRID:
            rows.append({"skills": label, "f": f, "threshold": thr, "growth": g,
                         "days": m.days_to_threshold(thr, e0, g)})
    return pd.DataFrame(rows)


def setup_fonts():
    plt.rcParams["font.family"] = "sans-serif"
    plt.rcParams["font.sans-serif"] = ["Century Gothic", "TeX Gyre Adventor", "Avenir",
                                       "Futura", "Arial", "DejaVu Sans"]
    logging.getLogger("matplotlib.font_manager").setLevel(logging.ERROR)


def style(ax):
    for s in ("top", "right"):
        ax.spines[s].set_visible(False)
    for s in ("left", "bottom"):
        ax.spines[s].set_color(LIGHT)
    ax.tick_params(colors=MID, labelsize=9)
    ax.yaxis.grid(True, color=LIGHT, alpha=0.3, lw=0.6)
    ax.set_axisbelow(True)


def header(fig, label, title, note, left=0.07):
    t = fig.text(left, 0.955, "the socieTAI", color=PLUM, fontsize=9)
    fig.canvas.draw()
    x = fig.transFigure.inverted().transform((t.get_window_extent().x1, 0))[0]
    fig.text(x, 0.955, " – an independent research project on societal preparedness",
             color=LIGHT, fontsize=9)
    fig.text(left, 0.905, label, color=PLUM, fontsize=9)
    fig.text(left, 0.86, title, color=LIGHT, fontsize=15, fontweight="bold")
    fig.text(left, 0.025, note, color=MID, fontsize=9, style="italic")


def main_figure(curve, days, path):
    setup_fonts()
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(13, 6.4))
    fig.subplots_adjust(top=0.76, bottom=0.14, left=0.07, right=0.97, wspace=0.25)
    styles = {0: dict(color=LIGHT, lw=1.8, ls="--", label="only lost output (as v0.4)"),
              1: dict(color=PLUM, lw=2.6, ls="-", label="harm = value of the work (default)"),
              3: dict(color=DARK, lw=1.8, ls="-", label="harm = 3 × value of the work")}
    for h in HARM_LEVELS:
        c = curve[curve.harm_per_error == h]
        ax1.plot(c.f, c.threshold_vs_keep * 100, **styles[h])
    for f, lab in ((m.BASE["fallback_capacity"], "eroded skills"),
                   (m.BASE["fallback_capacity_intact"], "intact skills")):
        ax1.axvline(f, color=LIGHT, ls=":", lw=1)
        ax1.text(f + 0.01, 96, lab, color=MID, fontsize=9, style="italic", va="top")
    ax1.set_xlim(0, 1)
    ax1.set_ylim(0, 100)
    ax1.set_xlabel("Fallback capacity f (share of AI-dependent work people can do)",
                   color=DARK, fontsize=10)
    ax1.set_ylabel("Tolerated deterioration (% wrong output)", color=DARK, fontsize=10)
    ax1.set_title("Error level at which switching off becomes cheaper", loc="left",
                  color=LIGHT, fontsize=11.5, fontweight="bold")
    ax1.legend(frameon=False, loc="upper right", bbox_to_anchor=(1, 0.88),
               labelcolor=DARK, fontsize=9)
    style(ax1)

    for lab, color, lw in (("eroded", PLUM, 2.6), ("intact", DARK, 1.8)):
        d = days[days.skills == lab]
        thr = d.threshold.iloc[0]
        ax2.plot(d.growth * 100, d.days, color=color, lw=lw,
                 label=f"{lab} skills (threshold {thr * 100:.0f} % wrong)")
    ax2.text(19.8, 1.0, "intact skills: the threshold is below the starting error,\nso switching off pays at once",
             color=DARK, fontsize=9, ha="right", va="bottom")
    ax2.axhline(m.BASE["repair_duration"] + m.BASE["detection_day"], color=LIGHT, ls=":", lw=1)
    ax2.text(20, m.BASE["repair_duration"] + m.BASE["detection_day"] + 0.6, "repair done",
             color=MID, fontsize=9, style="italic", ha="right")
    ax2.set_xlim(1, 20)
    ax2.set_ylim(0, 40)
    ax2.set_xlabel("Daily growth of the error rate (%)", color=DARK, fontsize=10)
    ax2.set_ylabel("Days until the error reaches the threshold", color=DARK, fontsize=10)
    ax2.set_title("How long a worsening system is kept", loc="left",
                  color=LIGHT, fontsize=11.5, fontweight="bold")
    ax2.legend(frameon=False, loc="upper right", labelcolor=DARK, fontsize=9)
    style(ax2)
    header(fig, "MODEL VERSION 0.5  ·  TOLERATED DETERIORATION",
           "The fewer people can cover, the worse a system has to get before stopping pays",
           "Placeholder values; few providers, failure starting at 20 % wrong output; "
           "compares switching off with keeping the system unchecked. Right panel: harm = value of the work.")
    fig.savefig(path, dpi=200, facecolor="white")
    plt.close(fig)


# -----------------------------------------------------------------------------
# 2. Detection re-test
# -----------------------------------------------------------------------------

def detection_retest():
    """Arc elasticity of main-scenario damage to the detection day
    (day 3 vs day 5 around day 4)."""
    rows = []
    for response in ("shutdown", "best"):
        for g in (0.0, 0.05):
            for h in HARM_LEVELS:
                out = {}
                for td in (3, 4, 5):
                    p = m.make_parameters("few", "eroded")
                    p["detection_day"], p["harm_per_error"], p["error_growth"] = td, h, g
                    out[td] = m.damage(p, response=response)
                el = (out[5] - out[3]) / out[4] / (2 / 4) if out[4] else np.nan
                rows.append({"response_after_detection": response, "error_growth": g,
                             "harm_per_error": h, "damage_at_day4": out[4],
                             "extra_damage_per_day_of_delay": (out[5] - out[3]) / 2,
                             "elasticity": el})
    return pd.DataFrame(rows)


def defaults():
    rows = []
    for r in ("shutdown", "keep", "rule", "best"):
        parts = m.decompose(m.run_all_variants(response=r))
        rows.append({"response": r, **{k: v for k, v in parts["damage"].items()},
                     "breadth": parts["breadth"], "depth": parts["depth"],
                     "interaction": parts["interaction"], "price": parts["price"]})
    return pd.DataFrame(rows)


if __name__ == "__main__":
    OUT.mkdir(parents=True, exist_ok=True)
    pd.set_option("display.width", 200)
    d = defaults(); save(d, "v05_defaults_by_response.csv")
    print("Defaults (harm = 1):\n", d.round(0).to_string(index=False))

    curve = threshold_curve(); save(curve, "v05_threshold_curve.csv")
    print("\nThreshold curve (selected):\n",
          curve[curve.f.isin([0, 0.2, 0.3, 0.5, 0.8, 1.0])].round(3).to_string(index=False))
    days = days_curve(curve); save(days, "v05_days_to_threshold.csv")
    print("\nDays to threshold:\n", days[days.growth.isin([0.02, 0.05, 0.1, 0.2])].round(1).to_string(index=False))
    main_figure(curve, days, OUT / "v05_tolerated_deterioration.png")

    det = detection_retest(); save(det, "v05_detection_retest.csv")
    print("\nDetection re-test:\n", det.round(3).to_string(index=False))
