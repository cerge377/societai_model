"""
the socieTAI – Analyses for model version 0.7: stop rules set in advance
=========================================================================

1. Extra damage over the best decision, against the true harm per wrong
   output, for case-by-case decisions, a correctly set rule, a rule
   calibrated to observation, and rules set with harm under- or
   overestimated; eroded vs intact skills. Main figure.
2. Mis-set rules: when does a rule set with the wrong harm estimate still
   beat case-by-case decisions, and when does a too-strict rule cost more
   than it saves?
3. Does a rule replace skills? Damage with eroded skills and a rule,
   compared with intact skills and case-by-case decisions.
4. Global robustness check (all parameters drawn together).

Results in results/v07.
"""

import importlib.util
import logging
from multiprocessing import Pool
from pathlib import Path

import numpy as np
import pandas as pd
import matplotlib.pyplot as plt

HERE = Path(__file__).parent
spec = importlib.util.spec_from_file_location("m", HERE / "silent_failure_model_v07.py")
m = importlib.util.module_from_spec(spec)
spec.loader.exec_module(m)
OUT = m.OUTPUT_FOLDER

PLUM, DARK, MID, LIGHT = "#741B47", "#434343", "#888888", "#999999"
H_GRID = np.round(np.arange(0, 5.01, 0.25), 2)
DAILY_VALUE = m.BASE["milk_per_day"] * m.BASE["milk_price"]
METHODS = {"case_by_case": "case by case (misjudged harm, hesitation, lag)",
           "rule": "stop rule set in advance",
           "rule_calibrated": "stop rule calibrated to what can be observed",
           "rule_harm_x0.5": "rule set with harm underestimated (× 0.5)",
           "rule_harm_x2": "rule set with harm overestimated (× 2)"}


def save(df, name):
    df.to_csv(OUT / name, index=False, sep=";", decimal=",")


def curves(growth=0.0, tied=True):
    rows = []
    for skills in ("eroded", "intact"):
        for h in H_GRID:
            p = m.make_parameters("few", skills)
            p["harm_per_error"], p["error_growth"] = h, growth
            res = m.compare(p, tied)
            for key, r in res.items():
                rows.append({"skills": skills, "error_growth": growth,
                             "observation": "tied to skills" if tied else "independent",
                             "harm_per_error": h, "method": key,
                             "damage_days": r["damage"] / DAILY_VALUE,
                             "extra_days_vs_best": r["extra"] / DAILY_VALUE,
                             "off_day": r["off_day"]})
    return pd.DataFrame(rows)


# -----------------------------------------------------------------------------
# Figure
# -----------------------------------------------------------------------------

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


STYLES = {"case_by_case": dict(color=MID, lw=2.0, ls="--"),
          "rule": dict(color=PLUM, lw=2.6, ls="-"),
          "rule_calibrated": dict(color=DARK, lw=1.8, ls="-"),
          "rule_harm_x0.5": dict(color=LIGHT, lw=1.3, ls=":"),
          "rule_harm_x2": dict(color=LIGHT, lw=1.3, ls="-.")}


def main_figure(c, path):
    setup_fonts()
    fig, axes = plt.subplots(1, 2, figsize=(13, 6.6), sharey=True)
    fig.subplots_adjust(top=0.76, bottom=0.17, left=0.07, right=0.97, wspace=0.08)
    for ax, skills in zip(axes, ("eroded", "intact")):
        for key, st in STYLES.items():
            d = c[(c.skills == skills) & (c.method == key)]
            ax.plot(d.harm_per_error, d.extra_days_vs_best, label=METHODS[key], **st)
        ax.set_title(f"{skills.capitalize()} skills", loc="left", color=LIGHT,
                     fontsize=11.5, fontweight="bold")
        ax.set_xlabel("True harm per wrong output (× value of the work)", color=DARK, fontsize=10)
        ax.set_xlim(0, 5)
        style(ax)
    axes[0].text(0.15, 3.25, "Up to harm ≈ 4.75, case by case and the rule overlap:\nwithout skills, too little wrong output is\nnoticed for either to stop the system.\nThe calibrated rule stops it in time.",
                 color=DARK, fontsize=9, va="top")
    axes[0].set_ylabel("Extra damage over the best decision (days of output)", color=DARK, fontsize=10)
    axes[0].set_ylim(bottom=0)
    axes[1].legend(frameon=False, loc="upper left", labelcolor=DARK, fontsize=8.5)
    header(fig, "MODEL VERSION 0.7  ·  STOP RULES SET IN ADVANCE",
           "A stop rule helps only if the errors it counts can be seen",
           "Placeholder values; few providers, constant 20 % wrong output; rules and case-by-case decisions act on the wrong output\n"
           "actually noticed (more with skills). Compared with the best switch-off day in hindsight.")
    fig.savefig(path, dpi=200, facecolor="white")
    plt.close(fig)


# -----------------------------------------------------------------------------
# 2. Mis-set rules, 3. Does a rule replace skills?
# -----------------------------------------------------------------------------

def misset_grid():
    rows = []
    for skills in ("eroded", "intact"):
        for g in (0.0, 0.05):
            for h in (0.5, 1, 3, 5):
                for factor in (0.25, 0.5, 1, 2, 4):
                    p = m.make_parameters("few", skills)
                    p.update(harm_per_error=h, error_growth=g)
                    best = m.best_decision(p)[0]
                    case = m.simulate(p, "case")[0]
                    q = dict(p); q["planning_harm_factor"] = factor
                    rule = m.simulate(q, "rule")[0]
                    rows.append({"skills": skills, "error_growth": g, "harm_per_error": h,
                                 "planning_harm_factor": factor,
                                 "rule_extra_days": round((rule - best) / DAILY_VALUE, 2),
                                 "case_extra_days": round((case - best) / DAILY_VALUE, 2),
                                 "rule_better": rule < case - 1e-6,
                                 "rule_worse": rule > case + 1e-6})
    return pd.DataFrame(rows)


def skills_vs_rule():
    rows = []
    for g in (0.0, 0.05):
        for h in (1, 3, 5):
            out = {}
            for skills in ("eroded", "intact"):
                p = m.make_parameters("few", skills)
                p.update(harm_per_error=h, error_growth=g)
                out[(skills, "case")] = m.simulate(p, "case")[0]
                out[(skills, "rule")] = m.simulate(p, "rule")[0]
                q = dict(p); q["rule_calibrated"] = True
                out[(skills, "calibrated")] = m.simulate(q, "rule")[0]
                out[(skills, "best")] = m.best_decision(p)[0]
            gap = out[("eroded", "case")] - out[("intact", "case")]
            closed = lambda k: (out[("eroded", "case")] - out[("eroded", k)]) / gap if gap > 0 else np.nan
            rows.append({"error_growth": g, "harm_per_error": h,
                         **{f"{s}_{k}_days": round(v / DAILY_VALUE, 2) for (s, k), v in out.items()},
                         "skill_gap_closed_by_rule": round(closed("rule"), 2),
                         "skill_gap_closed_by_calibrated_rule": round(closed("calibrated"), 2),
                         "skill_gap_closed_by_best_decision": round(closed("best"), 2)})
    return pd.DataFrame(rows)


# -----------------------------------------------------------------------------
# 4. Global robustness check
# -----------------------------------------------------------------------------

N_DRAWS, SEED = 1000, 2028
INTEGER = {"detection_day", "detection_day_intact", "repair_duration", "switch_time",
           "switch_time_many", "fallback_ramp_up", "cutoff_duration", "warning_days",
           "decision_lag", "rule_lag"}
RANGED = [k for k, r in m.INPUTS.iterrows() if not pd.isna(r["min"])]

CONCLUSIONS = {
    "r1_rule_not_worse_eroded": "Eroded skills: a correctly set rule does at least as well as case-by-case decisions",
    "r2_rule_not_worse_intact": "Intact skills: same",
    "r3_calibrated_not_worse_eroded": "Eroded skills: a rule calibrated to observation does at least as well as case by case",
    "r4_rule_helps_more_eroded": "A rule helps more with eroded than with intact skills (where it helps at all)",
    "r5_misset_rule_not_worse_eroded": "Eroded skills: a rule set with a wrong harm estimate (× 0.25 to × 4) still does at least as well as case by case",
    "r6_skills_still_needed": "Eroded skills with a calibrated rule still do more damage than intact skills deciding case by case",
    "r7_calibrated_not_worse_eroded_indep": "Same as r3, with noticing independent of skills",
    "r8_too_strict_costs_low_harm": "Low true harm (< 1): a too-strict rule (harm × 4) does more damage than case by case",
}


def draw(rng):
    base = dict(m.BASE)
    for k in RANGED:
        lo, hi = m.INPUTS.loc[k, "min"], m.INPUTS.loc[k, "max"]
        v = rng.uniform(lo, hi)
        base[k] = round(v) if k in INTEGER else v
    base["planning_harm_factor"] = float(np.exp(rng.uniform(np.log(0.25), np.log(4))))
    return base


def evaluate(args):
    i, base = args
    out = {"draw": i, **{k: base[k] for k in RANGED}}
    res = {}
    for skills in ("eroded", "intact"):
        p = m.make_parameters("few", skills, base)
        q = dict(p); q["planning_harm_factor"] = 1.0
        res[skills] = m.compare(q, True, factors=())
        res[skills]["misset"] = m.simulate(p, "rule")[0]
        strict = dict(q); strict["planning_harm_factor"] = 4.0
        res[skills]["strict"] = m.simulate(strict, "rule")[0]
    pe = dict(m.make_parameters("few", "eroded", base)); pe["planning_harm_factor"] = 1.0
    indep = m.compare(pe, False, factors=())
    E, I = res["eroded"], res["intact"]
    tol = 1e-6
    out["r1_rule_not_worse_eroded"] = E["rule"]["damage"] <= E["case_by_case"]["damage"] + tol
    out["r2_rule_not_worse_intact"] = I["rule"]["damage"] <= I["case_by_case"]["damage"] + tol
    out["r3_calibrated_not_worse_eroded"] = E["rule_calibrated"]["damage"] <= E["case_by_case"]["damage"] + tol
    ben_e = E["case_by_case"]["damage"] - E["rule_calibrated"]["damage"]
    ben_i = I["case_by_case"]["damage"] - I["rule_calibrated"]["damage"]
    out["r4_rule_helps_more_eroded"] = (ben_e > ben_i) if (ben_e > tol or ben_i > tol) else np.nan
    out["r5_misset_rule_not_worse_eroded"] = E["misset"] <= E["case_by_case"]["damage"] + tol
    out["r6_skills_still_needed"] = E["rule_calibrated"]["damage"] > I["case_by_case"]["damage"] + tol
    out["r7_calibrated_not_worse_eroded_indep"] = indep["rule_calibrated"]["damage"] <= indep["case_by_case"]["damage"] + tol
    out["r8_too_strict_costs_low_harm"] = (E["strict"] > E["case_by_case"]["damage"] + tol) if base["harm_per_error"] < 1 else np.nan
    for s in ("eroded", "intact"):
        for k in ("case_by_case", "rule", "rule_calibrated"):
            out[f"extra_{s}_{k}"] = res[s][k]["extra"] / DAILY_VALUE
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
    pd.set_option("display.width", 260)
    pd.set_option("display.max_colwidth", 110)

    c = pd.concat([curves(0.0, True), curves(0.05, True), curves(0.0, False)], ignore_index=True)
    save(c, "v07_rule_curves.csv")
    main_figure(c[(c.error_growth == 0) & (c.observation == "tied to skills")], OUT / "v07_stop_rules.png")
    show = c[(c.error_growth == 0) & (c.observation == "tied to skills") & c.harm_per_error.isin([0.5, 1, 3, 5])]
    print(show.pivot_table(index=["skills", "harm_per_error"], columns="method",
                           values="extra_days_vs_best").round(2).to_string())

    ms = misset_grid(); save(ms, "v07_misset_rules.csv")
    print("\nMis-set rules (rule better / worse than case by case), by planning factor:\n",
          ms.groupby(["skills", "planning_harm_factor"])[["rule_better", "rule_worse"]].mean().round(2).to_string())

    sv = skills_vs_rule(); save(sv, "v07_skills_vs_rule.csv")
    print("\nDoes a rule replace skills?\n", sv.to_string(index=False))

    rng = np.random.default_rng(SEED)
    bases = [(i, draw(rng)) for i in range(N_DRAWS)]
    with Pool(2) as pool:
        results = pool.map(evaluate, bases, chunksize=25)
    table = pd.DataFrame(results)
    save(table, "robustness/v07_global_draws.csv")
    summary = summarize(table); save(summary, "robustness/v07_global_summary.csv")
    print("\nGlobal robustness:\n", summary.to_string(index=False))
    for s in ("eroded", "intact"):
        print(s, "median extra days: case", round(table[f"extra_{s}_case_by_case"].median(), 2),
              "rule", round(table[f"extra_{s}_rule"].median(), 2),
              "calibrated", round(table[f"extra_{s}_rule_calibrated"].median(), 2),
              "| mean: case", round(table[f"extra_{s}_case_by_case"].mean(), 2),
              "rule", round(table[f"extra_{s}_rule"].mean(), 2),
              "calibrated", round(table[f"extra_{s}_rule_calibrated"].mean(), 2))
