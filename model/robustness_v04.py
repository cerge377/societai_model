"""
the socieTAI – Robustness checks for model version 0.4
=======================================================

Tests whether the v0.4 messages hold when assumptions change:
    1. Screening of the NEW results (each parameter at min and max)
    2. Check quality not tied to skills (q = f/2, q = 2f, q fixed at 0.5)
    3. A simple rule instead of the best mix
    4. Cut-off: how many alternatives survive, and how long it lasts

Results are saved to results/v04/robustness.
"""

import importlib.util
from pathlib import Path

import numpy as np
import pandas as pd

HERE = Path(__file__).parent
spec = importlib.util.spec_from_file_location("m", HERE / "silent_failure_model_v04.py")
m = importlib.util.module_from_spec(spec)
spec.loader.exec_module(m)
OUT = HERE.parent / "results" / "v04" / "robustness"


# -----------------------------------------------------------------------------
# The messages to test, as numbers computed from one parameter basket
# -----------------------------------------------------------------------------

def messages(base=None):
    """Key numbers behind each v0.4 message, for a given set of base values."""
    p_main = m.make_parameters("few", "eroded", base)
    p_intact = m.make_parameters("few", "intact", base)
    out = {}

    # A. Price of switching off (main scenario): switch off minus keep
    shut, keep = m.damage(p_main, response="shutdown"), m.damage(p_main, response="keep")
    out["A_price_of_switching_off"] = shut - keep
    out["A_switch_off_vs_keep_ratio"] = shut / keep if keep > 0 else np.inf

    # B. Skills count twice: best-mix damage with eroded vs intact skills
    out["B_best_eroded"] = m.damage(p_main, response="best")
    out["B_best_intact"] = m.damage(p_intact, response="best")

    # C. Silent failure: share of the price of dependency from the combination
    parts = m.decompose(m.run_all_variants(base))
    out["C_interaction_share_silent"] = parts["interaction"] / parts["price"] if parts["price"] else np.nan

    # D. Cut-off: share of the price of dependency from eroded skills alone,
    #    and from the combination
    cut = m.decompose(m.run_all_variants(base, trigger="cutoff"))
    out["D_depth_share_cutoff"] = cut["depth"] / cut["price"] if cut["price"] else np.nan
    out["D_interaction_share_cutoff"] = cut["interaction"] / cut["price"] if cut["price"] else np.nan

    # E. Warning: share of damage saved by 7 days' notice, eroded vs intact
    for skills, p in (("eroded", p_main), ("intact", p_intact)):
        p0 = dict(p); p0["warning_days"] = 0
        no_warning = m.damage(p0, trigger="cutoff")
        q = dict(p); q["warning_days"] = 7
        week = m.damage(q, trigger="cutoff")
        out[f"E_warning_saves_{skills}"] = 1 - week / no_warning if no_warning else np.nan
    return out


MESSAGES = {
    "A_switch_off_vs_keep_ratio": "Switching off costs more than keeping (ratio > 1)",
    "B_best_eroded": "Checking helps little without skills (best mix, eroded)",
    "B_best_intact": "Checking removes the damage with skills (best mix, intact)",
    "C_interaction_share_silent": "Silent failure: share from the combination",
    "D_depth_share_cutoff": "Cut-off: share from eroded skills alone",
    "D_interaction_share_cutoff": "Cut-off: share from the combination",
    "E_warning_saves_eroded": "Week's warning saves (eroded skills)",
    "E_warning_saves_intact": "Week's warning saves (intact skills)",
}


def check_1_screening():
    """Each parameter at its min and max, one at a time."""
    base_values = messages()
    rows = []
    for name, row in m.INPUTS.iterrows():
        if pd.isna(row["min"]) or pd.isna(row["max"]):
            continue
        for end in ("min", "max"):
            base = dict(m.BASE)
            base[name] = row[end]
            res = messages(base)
            rows.append({"parameter": name, "label": row["label"], "end": end,
                         "value": row[end], **res})
    table = pd.DataFrame(rows)
    summary = []
    for key, text in MESSAGES.items():
        col = table[key].replace([np.inf], np.nan)
        lo, hi = col.min(), col.max()
        worst = table.loc[col.idxmin()] if col.notna().any() else None
        best = table.loc[col.idxmax()] if col.notna().any() else None
        summary.append({"message": text, "baseline": base_values[key],
                        "lowest": lo, "lowest_when": f"{worst['label']} at {worst['end']}" if worst is not None else "",
                        "highest": hi, "highest_when": f"{best['label']} at {best['end']}" if best is not None else ""})
    return table, pd.DataFrame(summary)


def check_2_check_quality():
    """Best-mix damage across skill levels, for different check-quality assumptions."""
    variants = {"q = f (default)": {}, "q = f / 2 (checking harder)": {"check_quality_factor": 0.5},
                "q = 2f (checking easier)": {"check_quality_factor": 2.0},
                "q = 0.5, independent of skills": {"check_quality_fixed": 0.5}}
    rows = []
    for f in m.F_GRID:
        row = {"f": f}
        for label, extra in variants.items():
            p = m.make_parameters("few", "eroded")
            p["fallback_capacity"] = f
            p.update(extra)
            row[label] = m.damage(p, response="best")
        p = m.make_parameters("few", "eroded"); p["fallback_capacity"] = f
        row["switch off"] = m.damage(p, response="shutdown")
        row["keep"] = m.damage(p, response="keep")
        rows.append(row)
    return pd.DataFrame(rows)


def check_3_rule_vs_best():
    """A simple rule (keep it all, check what staff can) against the best mix."""
    rows = []
    for f in m.F_GRID:
        p = m.make_parameters("few", "eroded")
        p["fallback_capacity"] = f
        rows.append({"f": f, "best mix": m.damage(p, response="best"),
                     "simple rule": m.damage(p, response="rule"),
                     "keep": m.damage(p, response="keep"),
                     "switch off": m.damage(p, response="shutdown")})
    curve = pd.DataFrame(rows)
    parts = {}
    for r in ("shutdown", "keep", "rule", "best"):
        d = m.decompose(m.run_all_variants(response=r))
        parts[r] = {"main": d["damage"]["Main scenario"], "breadth": d["breadth"],
                    "depth": d["depth"], "interaction": d["interaction"], "price": d["price"],
                    "interaction_share": d["interaction"] / d["price"] if d["price"] else np.nan}
    return curve, pd.DataFrame(parts).T


def check_4_cutoff():
    """Cut-off decomposition for different shares of surviving alternatives
    and different durations."""
    rows = []
    for factor in (0.0, 0.25, 0.5, 0.75, 1.0):
        for duration in (7, 14, 28):
            base = dict(m.BASE)
            base["cutoff_switch_factor"], base["cutoff_duration"] = factor, duration
            d = m.decompose(m.run_all_variants(base, trigger="cutoff"))
            rows.append({"alternatives_left": factor, "duration_days": duration,
                         "price": d["price"], "breadth": d["breadth"], "depth": d["depth"],
                         "interaction": d["interaction"],
                         "depth_share": d["depth"] / d["price"] if d["price"] else np.nan,
                         "interaction_share": d["interaction"] / d["price"] if d["price"] else np.nan})
    return pd.DataFrame(rows)


if __name__ == "__main__":
    OUT.mkdir(parents=True, exist_ok=True)
    pd.set_option("display.width", 200)
    save = lambda df, name: df.to_csv(OUT / name, index=False, sep=";", decimal=",")

    table, summary = check_1_screening()
    save(table, "check1_screening_all.csv"); save(summary, "check1_screening_summary.csv")
    print("CHECK 1: screening of the new messages\n", summary.round(2).to_string(index=False))

    q = check_2_check_quality(); save(q, "check2_check_quality.csv")
    print("\nCHECK 2: best-mix damage by check-quality assumption\n", q.round(0).to_string(index=False))

    curve, parts = check_3_rule_vs_best()
    save(curve, "check3_rule_vs_best.csv"); parts.to_csv(OUT / "check3_decomposition_by_response.csv", sep=";", decimal=",")
    print("\nCHECK 3: rule vs best\n", curve.round(0).to_string(index=False))
    print("\nDecomposition by response (silent failure)\n", parts.round(2).to_string())

    cut = check_4_cutoff(); save(cut, "check4_cutoff.csv")
    print("\nCHECK 4: cut-off\n", cut.round(2).to_string(index=False))
