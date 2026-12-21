"""
the socieTAI – Analyses for model version 0.6
==============================================

1. Cost of misjudgment and days kept too long, against the true harm per
   wrong output, for eroded and intact skills; harm perception tied to
   skills (default) and independent of skills (comparison). Main figure.
2. Which bias matters most: misjudged harm, status-quo bias, decision lag,
   alone and together.
3. Global robustness check of the new conclusions (all parameters drawn
   together, including the three bias parameters).

Results in results/v06.
"""

import importlib.util
import logging
from multiprocessing import Pool
from pathlib import Path

import numpy as np
import pandas as pd
import matplotlib.pyplot as plt

HERE = Path(__file__).parent
spec = importlib.util.spec_from_file_location("m", HERE / "silent_failure_model_v06.py")
m = importlib.util.module_from_spec(spec)
spec.loader.exec_module(m)
OUT = m.OUTPUT_FOLDER

PLUM, DARK, MID, LIGHT = "#741B47", "#434343", "#888888", "#999999"
H_GRID = np.round(np.arange(0, 5.01, 0.25), 2)
DAILY_VALUE = m.BASE["milk_per_day"] * m.BASE["milk_price"]


def save(df, name):
    df.to_csv(OUT / name, index=False, sep=";", decimal=",")


# -----------------------------------------------------------------------------
# 1. Cost of misjudgment against true harm
# -----------------------------------------------------------------------------

def misjudgment_curve(growth=0.0):
    rows = []
    for skills in ("eroded", "intact"):
        for tied in (True, False):
            for h in H_GRID:
                p = m.make_parameters("few", skills)
                p["harm_per_error"], p["error_growth"] = h, growth
                o = m.decide_outcome(p, tied)
                rows.append({"skills": skills, "perception": "tied to skills" if tied else "independent",
                             "error_growth": growth, "harm_per_error": h,
                             "cost_of_misjudgment_days": o["cost_of_misjudgment"] / DAILY_VALUE,
                             "days_kept_too_long": o["days_kept_too_long"],
                             "off_day_biased": o["off_day_biased"], "off_day_best": o["off_day_best"],
                             "damage_biased_days": o["damage_biased"] / DAILY_VALUE,
                             "damage_best_days": o["damage_best"] / DAILY_VALUE})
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
    fig.text(left, 0.018, note, color=MID, fontsize=9, style="italic")


def main_figure(curve, path):
    setup_fonts()
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(13, 6.4))
    fig.subplots_adjust(top=0.76, bottom=0.16, left=0.07, right=0.97, wspace=0.25)
    styles = {("eroded", "tied to skills"): dict(color=PLUM, lw=2.6, ls="-", label="eroded skills"),
              ("intact", "tied to skills"): dict(color=DARK, lw=1.8, ls="-", label="intact skills"),
              }
    for (skills, perc), st in styles.items():
        c = curve[(curve.skills == skills) & (curve.perception == perc)]
        ax1.plot(c.harm_per_error, c.cost_of_misjudgment_days, **st)
        ax2.step(c.harm_per_error, c.days_kept_too_long, where="mid", **st)
    ax1.set_xlabel("True harm per wrong output (× value of the work)", color=DARK, fontsize=10)
    ax1.set_ylabel("Extra damage (days of normal output)", color=DARK, fontsize=10)
    ax1.set_title("Cost of misjudgment", loc="left", color=LIGHT, fontsize=11.5, fontweight="bold")
    ax1.set_xlim(0, 5)
    ax1.set_ylim(bottom=0)
    ax1.legend(frameon=False, loc="upper left", labelcolor=DARK, fontsize=8.5)
    style(ax1)
    ax2.axhline(0, color=LIGHT, lw=0.8)
    ax2.set_xlabel("True harm per wrong output (× value of the work)", color=DARK, fontsize=10)
    ax2.set_ylabel("Days run too long (+) or switched off too early (−)", color=DARK, fontsize=10)
    ax2.set_title("Switched off too late", loc="left", color=LIGHT, fontsize=11.5, fontweight="bold")
    ax2.set_xlim(0, 5)
    style(ax2)
    header(fig, "MODEL VERSION 0.6  ·  DECIDING UNDER MISJUDGMENT",
           "Without skills, the trap returns where output is dangerous",
           "Placeholder values; few providers, constant 20 % wrong output, status-quo bias 1.25, decision lag 1 day; vs. the best "
           "switch-off day in hindsight.\nHarm perception independent of skills gives the same curves here.")
    fig.savefig(path, dpi=200, facecolor="white")
    plt.close(fig)


# -----------------------------------------------------------------------------
# 2. Which bias matters most
# -----------------------------------------------------------------------------

BIAS_SETS = {
    "misjudged harm only": dict(status_quo_bias=1.0, decision_lag=0),
    "status-quo bias only": dict(harm_perception_base=1.0, decision_lag=0),
    "decision lag only": dict(harm_perception_base=1.0, status_quo_bias=1.0),
    "all three": {},
}


def bias_breakdown():
    rows = []
    for skills in ("eroded", "intact"):
        for g in (0.0, 0.05):
            for h in (1, 3, 5):
                for label, over in BIAS_SETS.items():
                    p = m.make_parameters("few", skills)
                    p.update(harm_per_error=h, error_growth=g, **over)
                    o = m.decide_outcome(p)
                    rows.append({"skills": skills, "error_growth": g, "harm_per_error": h,
                                 "biases": label,
                                 "cost_of_misjudgment_days": round(o["cost_of_misjudgment"] / DAILY_VALUE, 2),
                                 "days_kept_too_long": o["days_kept_too_long"]})
    return pd.DataFrame(rows)


# -----------------------------------------------------------------------------
# 3. Global robustness check
# -----------------------------------------------------------------------------

N_DRAWS, SEED = 1000, 2027
INTEGER = {"detection_day", "detection_day_intact", "repair_duration", "switch_time",
           "switch_time_many", "fallback_ramp_up", "cutoff_duration", "warning_days", "decision_lag"}
RANGED = [k for k, r in m.INPUTS.iterrows() if not pd.isna(r["min"])]

CONCLUSIONS = {
    "d1_kept_too_long_dangerous_eroded":
        "Dangerous output (true harm >= 2), eroded skills: the faulty system runs longer than it should",
    "d2_switches_off_dangerous_intact":
        "Dangerous output, intact skills: the system is still switched off before the repair",
    "d3_misjudgment_costs_more_eroded_tied":
        "Misjudgment costs more with eroded than with intact skills (perception tied to skills)",
    "d4_misjudgment_costs_more_eroded_independent":
        "Same, with harm perception independent of skills",
}


def draw(rng):
    base = dict(m.BASE)
    for k in RANGED:
        lo, hi = m.INPUTS.loc[k, "min"], m.INPUTS.loc[k, "max"]
        v = rng.uniform(lo, hi)
        base[k] = round(v) if k in INTEGER else v
    return base


def evaluate(args):
    i, base = args
    out = {"draw": i, **{k: base[k] for k in RANGED}}
    res = {}
    for skills in ("eroded", "intact"):
        for tied in (True, False):
            res[(skills, tied)] = m.decide_outcome(m.make_parameters("few", skills, base), tied)
    dangerous = base["harm_per_error"] >= 2
    out["d1_kept_too_long_dangerous_eroded"] = (res[("eroded", True)]["days_kept_too_long"] > 0) if dangerous else np.nan
    out["d2_switches_off_dangerous_intact"] = (res[("intact", True)]["off_day_biased"] is not None) if dangerous else np.nan
    for key, tied in (("d3_misjudgment_costs_more_eroded_tied", True),
                      ("d4_misjudgment_costs_more_eroded_independent", False)):
        ce, ci = res[("eroded", tied)]["cost_of_misjudgment"], res[("intact", tied)]["cost_of_misjudgment"]
        out[key] = (ce > ci) if (ce > 1e-6 or ci > 1e-6) else np.nan
    for (skills, tied), o in res.items():
        out[f"cost_{skills}_{'tied' if tied else 'indep'}"] = o["cost_of_misjudgment"]
    return out


def summarize(table):
    rows = []
    for key, text in CONCLUSIONS.items():
        col = table[key].dropna().astype(bool)
        share = col.mean() if len(col) else np.nan
        drivers = ""
        if len(col) and 0.005 < share < 0.995:
            sub = table.loc[col.index]
            diffs = {}
            for k in RANGED:
                sd = sub[k].std()
                if sd > 0:
                    diffs[k] = (sub.loc[~col, k].mean() - sub.loc[col, k].mean()) / sd
            top = sorted(diffs.items(), key=lambda kv: -abs(kv[1]))[:3]
            drivers = "; ".join(f"{m.INPUTS.loc[k, 'label']} {'high' if d > 0 else 'low'}" for k, d in top)
        rows.append({"conclusion": text, "key": key, "draws": len(col),
                     "holds_share": round(share, 3), "fails_mostly_when": drivers})
    return pd.DataFrame(rows)


if __name__ == "__main__":
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / "robustness").mkdir(exist_ok=True)
    pd.set_option("display.width", 250)
    pd.set_option("display.max_colwidth", 100)

    curve = pd.concat([misjudgment_curve(0.0), misjudgment_curve(0.05)], ignore_index=True)
    save(curve, "v06_misjudgment_curve.csv")
    main_figure(curve[curve.error_growth == 0.0], OUT / "v06_misjudgment.png")
    print(curve[(curve.error_growth == 0) & curve.harm_per_error.isin([0, 1, 2, 3, 5])]
          [["skills", "perception", "harm_per_error", "cost_of_misjudgment_days",
            "days_kept_too_long", "off_day_biased", "off_day_best"]].round(2).to_string(index=False))

    bias = bias_breakdown(); save(bias, "v06_bias_breakdown.csv")
    print("\nBias breakdown:\n", bias.pivot_table(index=["skills", "error_growth", "harm_per_error"],
                                                   columns="biases", values="cost_of_misjudgment_days").round(2).to_string())

    rng = np.random.default_rng(SEED)
    bases = [(i, draw(rng)) for i in range(N_DRAWS)]
    with Pool(2) as pool:
        results = pool.map(evaluate, bases, chunksize=25)
    table = pd.DataFrame(results)
    save(table, "robustness/v06_global_draws.csv")
    summary = summarize(table); save(summary, "robustness/v06_global_summary.csv")
    print("\nGlobal robustness:\n", summary.to_string(index=False))
    for c in ("cost_eroded_tied", "cost_intact_tied", "cost_eroded_indep", "cost_intact_indep"):
        print(c, "median days:", round(table[c].median() / DAILY_VALUE, 2),
              "| mean days:", round(table[c].mean() / DAILY_VALUE, 2))
