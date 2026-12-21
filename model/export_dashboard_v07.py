"""
the socieTAI – Results export for the dashboard, model version 0.7
===================================================================

Writes results/v07/dashboard/runs.json (format_version 1.2): everything the
v0.5 file holds (runs with the response toggle, comparisons, thresholds),
plus a new `decisions` block for dashboard view A ("When does stopping
pay?"), built from the v0.6 and v0.7 results:

    decisions.methods             how each way of deciding is labelled
    decisions.curves              extra damage over the best decision, against
                                  the true harm per wrong output, for each way
                                  of deciding; eroded vs intact skills; constant
                                  and growing errors; noticing tied to skills or
                                  independent (v0.7)
    decisions.misjudgment         cost of misjudgment and days kept too long
                                  (v0.6)
    decisions.bias_breakdown      which bias matters (v0.6)
    decisions.misset_rules        rules set with harm under- or overestimated
    decisions.skills_vs_rule      does a rule replace skills?
    robustness                    the global robustness summaries of v0.5,
                                  v0.6 and v0.7

All damage figures in days of normal output (no euros needed for view A).
Run analyses_v05.py, analyses_v06.py and analyses_v07.py first.
"""

import importlib.util
import json
from datetime import date
from pathlib import Path

import numpy as np
import pandas as pd

HERE = Path(__file__).parent
RESULTS = HERE.parent / "results"
OUT = RESULTS / "v07" / "dashboard"

spec = importlib.util.spec_from_file_location("ex05", HERE / "export_dashboard_v05.py")
ex05 = importlib.util.module_from_spec(spec)
spec.loader.exec_module(ex05)

NEW_LAYERS = {
    "harm_perception_base": "decision", "harm_perception_fixed": "decision",
    "status_quo_bias": "decision", "decision_lag": "decision",
    "error_observation_base": "decision", "error_observation_fixed": "decision",
    "rule_lag": "decision", "planning_harm_factor": "decision",
}
NEW_LABELS = {
    "harm_perception_base": ("Harm seen without skills", "Erkannter Schaden ohne Fähigkeiten"),
    "harm_perception_fixed": ("Harm seen, independent of skills", "Erkannter Schaden, unabhängig von Fähigkeiten"),
    "status_quo_bias": ("Status-quo bias", "Status-quo-Verzerrung"),
    "decision_lag": ("Decision lag", "Entscheidungsverzögerung"),
    "error_observation_base": ("Wrong output noticed without skills", "Bemerkte Fehlleistung ohne Fähigkeiten"),
    "error_observation_fixed": ("Wrong output noticed, independent of skills", "Bemerkte Fehlleistung, unabhängig von Fähigkeiten"),
    "rule_lag": ("Implementation lag of a stop rule", "Umsetzungsverzögerung einer Abschaltregel"),
    "planning_harm_factor": ("Harm estimate when the rule is set", "Schadensschätzung beim Festlegen der Regel"),
}
METHODS = [
    {"key": "best", "label": {"en": "best decision in hindsight", "de": "beste Entscheidung im Nachhinein"}},
    {"key": "case_by_case", "label": {"en": "case by case", "de": "von Fall zu Fall"}},
    {"key": "rule", "label": {"en": "stop rule set in advance", "de": "vorab festgelegte Abschaltregel"}},
    {"key": "rule_calibrated", "label": {"en": "stop rule calibrated to what can be observed",
                                          "de": "Abschaltregel, auf das Beobachtbare abgestimmt"}},
    {"key": "rule_harm_x0.5", "label": {"en": "rule set with harm underestimated", "de": "Regel mit unterschätztem Schaden"}},
    {"key": "rule_harm_x2", "label": {"en": "rule set with harm overestimated", "de": "Regel mit überschätztem Schaden"}},
]


def records(path, rename=None, keep=None):
    df = pd.read_csv(path, sep=";", decimal=",")
    if keep:
        df = df[keep]
    if rename:
        df = df.rename(columns=rename)
    df = df.replace({np.nan: None})
    out = []
    for row in df.to_dict(orient="records"):
        out.append({k: (round(v, 3) if isinstance(v, float) else v) for k, v in row.items()})
    return out


def build():
    ex05.LAYER.update(NEW_LAYERS)
    ex05.CONCEPT_LABEL.update(NEW_LABELS)
    data = ex05.build()
    data["format_version"] = "1.2"
    data["model_version"] = "0.7"
    data["runs_model_version"] = "0.5"
    data["created"] = date.today().isoformat()
    data["units"]["decisions"] = ("days of normal output; extra damage is measured against the best "
                                  "switch-off day in hindsight (true harm, no bias, no lag)")
    data["decisions"] = {
        "methods": METHODS,
        "defaults": {"error_rate": ex05.m.BASE["error_rate"], "status_quo_bias": ex05.m.BASE["status_quo_bias"],
                     "decision_lag": ex05.m.BASE["decision_lag"], "rule_lag": ex05.m.BASE["rule_lag"],
                     "harm_perception_base": ex05.m.BASE["harm_perception_base"],
                     "error_observation_base": ex05.m.BASE["error_observation_base"]},
        "curves": records(RESULTS / "v07" / "v07_rule_curves.csv"),
        "misjudgment": records(RESULTS / "v06" / "v06_misjudgment_curve.csv",
                               keep=["skills", "perception", "error_growth", "harm_per_error",
                                     "cost_of_misjudgment_days", "days_kept_too_long",
                                     "off_day_biased", "off_day_best"]),
        "bias_breakdown": records(RESULTS / "v06" / "v06_bias_breakdown.csv"),
        "misset_rules": records(RESULTS / "v07" / "v07_misset_rules.csv"),
        "skills_vs_rule": records(RESULTS / "v07" / "v07_skills_vs_rule.csv"),
    }
    data["robustness"] = {
        "v0.5": records(RESULTS / "v05" / "robustness" / "v05_global_summary.csv"),
        "v0.6": records(RESULTS / "v06" / "robustness" / "v06_global_summary.csv"),
        "v0.7": records(RESULTS / "v07" / "robustness" / "v07_global_summary.csv"),
    }
    return data


if __name__ == "__main__":
    OUT.mkdir(parents=True, exist_ok=True)
    data = build()
    path = OUT / "runs.json"
    path.write_text(json.dumps(data, ensure_ascii=False, separators=(",", ":")))
    print(f"{len(data['runs'])} runs, {len(data['decisions']['curves'])} decision curve points, "
          f"{path.stat().st_size / 1e6:.1f} MB -> {path}")
