"""
the socieTAI – Global robustness check for model version 0.5
=============================================================

All parameters with a range are drawn TOGETHER, uniformly between their min
and max (days rounded to whole days), N times. For each draw, the model tests
a list of qualitative conclusions. The result: for each conclusion, the share
of draws in which it holds, and which parameters it depends on when it fails.

This does not test whether the numbers are right. It tests whether the
conclusions depend on the particular numbers we guessed.

Results in results/v05/robustness.
"""

import importlib.util
from multiprocessing import Pool
from pathlib import Path

import numpy as np
import pandas as pd

HERE = Path(__file__).parent
spec = importlib.util.spec_from_file_location("m", HERE / "silent_failure_model_v05.py")
m = importlib.util.module_from_spec(spec)
spec.loader.exec_module(m)
OUT = m.OUTPUT_FOLDER / "robustness"

N_DRAWS = 1000
SEED = 2026
INTEGER = {"detection_day", "detection_day_intact", "repair_duration", "switch_time",
           "switch_time_many", "fallback_ramp_up", "cutoff_duration", "warning_days"}
RANGED = [k for k, r in m.INPUTS.iterrows() if not pd.isna(r["min"])]

CONCLUSIONS = {
    "c1_switch_off_costs_more_eroded":
        "Eroded skills: switching off does more damage than keeping the faulty system",
    "c2_same_constant_errors":
        "Same, with constant errors",
    "c3_switch_off_cheaper_intact":
        "Intact skills: switching off does less damage than keeping the system",
    "c4_threshold_rises_as_f_falls":
        "Tolerated deterioration is higher with low than with high fallback capacity",
    "c5_threshold_falls_with_harm":
        "More harm per error lowers the tolerated deterioration",
    "c6_checking_needs_skills":
        "Keeping and checking does less damage with intact than with eroded skills",
    "c7_superadditive_switch_off":
        "Silent failure, switching off: the two dependencies amplify each other",
    "c8_superadditive_best":
        "Silent failure, best response: the two dependencies amplify each other",
    "c9_warning_worth_more_with_skills":
        "Cut-off: a week's warning saves a larger share with intact skills",
    "c10_detection_delay_raises_damage":
        "A later detection raises the damage",
    "c11_detection_matters_more_with_harm":
        "A day's detection delay costs more once wrong output does harm",
}


def draw(rng):
    base = dict(m.BASE)
    for k in RANGED:
        lo, hi = m.INPUTS.loc[k, "min"], m.INPUTS.loc[k, "max"]
        v = rng.uniform(lo, hi)
        base[k] = round(v) if k in INTEGER else v
    return base


def threshold_at(base, **overrides):
    p = m.make_parameters("few", "eroded", base)
    p.update(overrides)
    return m.threshold_simulated(p, "keep", tol=0.005)


def evaluate(args):
    i, base = args
    out = {"draw": i, **{k: base[k] for k in RANGED}}
    pe, pi = m.make_parameters("few", "eroded", base), m.make_parameters("few", "intact", base)

    shut, keep = m.damage(pe, response="shutdown"), m.damage(pe, response="keep")
    out["c1_switch_off_costs_more_eroded"] = shut > keep
    q = dict(pe); q["error_growth"] = 0.0
    out["c2_same_constant_errors"] = m.damage(q, response="shutdown") > m.damage(q, response="keep")
    out["c3_switch_off_cheaper_intact"] = m.damage(pi, response="shutdown") < m.damage(pi, response="keep")

    t_low, t_high = threshold_at(base, fallback_capacity=0.2), threshold_at(base, fallback_capacity=0.8)
    out["c4_threshold_rises_as_f_falls"] = t_low > t_high
    out["c5_threshold_falls_with_harm"] = threshold_at(base, harm_per_error=0.0) > threshold_at(base, harm_per_error=3.0)

    q_lo = dict(pe); q_lo["fallback_capacity"] = 0.2
    q_hi = dict(pe); q_hi["fallback_capacity"] = 0.8
    out["c6_checking_needs_skills"] = m.damage(q_hi, response="best") < m.damage(q_lo, response="best")

    out["c7_superadditive_switch_off"] = m.decompose(m.run_all_variants(base))["interaction"] > 1e-6
    out["c8_superadditive_best"] = m.decompose(m.run_all_variants(base, response="best"))["interaction"] > 1e-6

    saves = {}
    for skills in ("eroded", "intact"):
        p = m.make_parameters("few", skills, base)
        p0 = dict(p); p0["warning_days"] = 0
        p7 = dict(p); p7["warning_days"] = 7
        d0 = m.damage(p0, trigger="cutoff")
        saves[skills] = (1 - m.damage(p7, trigger="cutoff") / d0) if d0 > 0 else np.nan
    out["c9_warning_worth_more_with_skills"] = (saves["intact"] > saves["eroded"]
                                               if not np.isnan(saves["intact"]) else np.nan)

    d_now = m.damage(pe)
    later = dict(pe); later["detection_day"] = pe["detection_day"] + 1
    effect = m.damage(later) - d_now
    out["c10_detection_delay_raises_damage"] = effect > 0
    p0 = dict(pe); p0["harm_per_error"] = 0.0
    later0 = dict(p0); later0["detection_day"] = p0["detection_day"] + 1
    effect0 = m.damage(later0) - m.damage(p0)
    out["c11_detection_matters_more_with_harm"] = (effect > effect0) if base["harm_per_error"] > 0.05 else np.nan
    return out


def summarize(table):
    """Share of draws in which each conclusion holds; for those that fail
    sometimes, the parameters that differ most between holding and failing
    draws (standardized difference in means)."""
    rows = []
    for key, text in CONCLUSIONS.items():
        col = table[key].dropna().astype(bool)
        share = col.mean()
        drivers = ""
        if 0.005 < share < 0.995:
            sub = table.loc[col.index]
            diffs = {}
            for k in RANGED:
                sd = sub[k].std()
                if sd > 0:
                    diffs[k] = (sub.loc[~col, k].mean() - sub.loc[col, k].mean()) / sd
            top = sorted(diffs.items(), key=lambda kv: -abs(kv[1]))[:3]
            drivers = "; ".join(f"{m.INPUTS.loc[k, 'label']} {'high' if d > 0 else 'low'}"
                                for k, d in top)
        rows.append({"conclusion": text, "key": key, "draws": len(col),
                     "holds_share": round(share, 3), "fails_mostly_when": drivers})
    return pd.DataFrame(rows)


if __name__ == "__main__":
    OUT.mkdir(parents=True, exist_ok=True)
    rng = np.random.default_rng(SEED)
    bases = [(i, draw(rng)) for i in range(N_DRAWS)]
    with Pool(2) as pool:
        results = pool.map(evaluate, bases, chunksize=25)
    table = pd.DataFrame(results)
    table.to_csv(OUT / "v05_global_draws.csv", index=False, sep=";", decimal=",")
    summary = summarize(table)
    summary.to_csv(OUT / "v05_global_summary.csv", index=False, sep=";", decimal=",")
    pd.set_option("display.width", 250)
    pd.set_option("display.max_colwidth", 90)
    print(summary.to_string(index=False))
