"""
the socieTAI – Results export for the dashboard (view 1), model version 0.5
============================================================================

Writes one versioned results file that the dashboard reads; the dashboard
never computes damage itself (concept note, section 4).

    results/v05/dashboard/runs.json

Contents:
    - metadata: model version, date, sector, region, trigger, response, caveat
    - parameters: every model parameter with layer, unit, default, range,
      source tag, confidence, and labels in English and German
    - sliders: the 5 parameters varied in the grid, with their grid values
    - runs: one run per grid point and variant (3^5 x 4 = 972 runs), each
      with daily series and a summary
    - comparisons: for each grid point, the price of dependency and its split
      into breadth, depth and interaction (so the dashboard only displays it)
    - NEW in v0.5: a response toggle (switch off / keep unchecked / keep and
      check), damage split into lost output and harm from wrong output, and a
      thresholds block (tolerated deterioration per grid point, plus a curve
      against fallback capacity for several levels of harm per error)
    - measures: empty for now (view 2)

Daily series are stored as column arrays, in shares of normal daily output
("concepts, not milk"), to keep the file small.
"""

import importlib.util
import itertools
import json

import numpy as np
from datetime import date
from pathlib import Path

HERE = Path(__file__).parent
spec = importlib.util.spec_from_file_location("m", HERE / "silent_failure_model_v05.py")
m = importlib.util.module_from_spec(spec)
spec.loader.exec_module(m)

OUT = HERE.parent / "results" / "v05" / "dashboard"
MODEL_VERSION = "0.5"

# -----------------------------------------------------------------------------
# Parameter layers and bilingual labels (concept note, section 4.2 and 4.6)
# -----------------------------------------------------------------------------

LAYER = {
    # institution or sector: later the only "your settings" layer
    "ai_share": "institution", "fallback_capacity": "institution",
    "fallback_ramp_up": "institution", "switch_share": "institution",
    "switch_time": "institution", "spare_capacity": "institution",
    "tank_days": "institution", "start_tank_days": "institution",
    "check_effort": "institution",
    # country
    "region_farms": "country", "milk_per_day": "country", "milk_price": "country",
    # AI-specific and uncertain: always shown as ranges
    "error_rate": "ai", "detection_day": "ai", "repair_duration": "ai",
    "error_growth": "ai", "recovery_speed": "ai",
    # comparison cases (counterfactual "intact skills" and "many providers")
    "fallback_capacity_intact": "comparison", "detection_day_intact": "comparison",
    "switch_share_many": "comparison", "switch_time_many": "comparison",
    # deliberate cut-off (not used in view 1)
    "harm_per_error": "ai",
    "cutoff_duration": "cutoff", "warning_days": "cutoff", "cutoff_switch_factor": "cutoff",
}

CONCEPT_LABEL = {   # generic labels for the interface, English / German
    "ai_share": ("Reliance on one AI system", "Abhängigkeit von einem KI-System"),
    "fallback_capacity": ("Manual capacity (expected)", "Manuelle Kapazität (erwartet)"),
    "fallback_ramp_up": ("Days to get manual work going", "Tage bis zur vollen Handarbeit"),
    "switch_share": ("Share that can switch (expected)", "Anteil, der wechseln kann (erwartet)"),
    "switch_time": ("Switching time (expected)", "Wechselzeit (erwartet)"),
    "spare_capacity": ("Spare capacity after repair", "Reservekapazität nach der Reparatur"),
    "tank_days": ("Buffer size", "Puffergröße"),
    "start_tank_days": ("Buffer already used at the start", "Zu Beginn belegter Puffer"),
    "check_effort": ("Effort to check AI output", "Aufwand, KI-Ergebnisse zu prüfen"),
    "region_farms": ("Dependent businesses in the region", "Abhängige Betriebe in der Region"),
    "milk_per_day": ("Output per business and day", "Leistung je Betrieb und Tag"),
    "milk_price": ("Price per unit of output", "Preis je Einheit"),
    "error_rate": ("Error rate of the faulty AI system", "Fehlerquote des fehlerhaften KI-Systems"),
    "detection_day": ("Detection delay (expected)", "Zeit bis zur Entdeckung (erwartet)"),
    "repair_duration": ("Repair time after detection", "Reparaturzeit nach der Entdeckung"),
    "error_growth": ("Daily growth of the error rate", "Tägliches Wachstum der Fehlerquote"),
    "recovery_speed": ("Recovery speed after repair", "Erholungsgeschwindigkeit nach der Reparatur"),
    "fallback_capacity_intact": ("Manual capacity, intact skills", "Manuelle Kapazität, intakte Fähigkeiten"),
    "detection_day_intact": ("Detection delay, intact skills", "Zeit bis zur Entdeckung, intakte Fähigkeiten"),
    "switch_share_many": ("Share that can switch, many providers", "Wechselanteil, viele Anbieter"),
    "switch_time_many": ("Switching time, many providers", "Wechselzeit, viele Anbieter"),
    "cutoff_duration": ("Cut-off duration", "Dauer der Abschaltung"),
    "warning_days": ("Advance warning", "Vorwarnzeit"),
    "cutoff_switch_factor": ("Alternatives left in a cut-off", "Verbleibende Alternativen bei Abschaltung"),
    "harm_per_error": ("Harm per wrong output", "Schaden je fehlerhafter Leistung"),
}

# -----------------------------------------------------------------------------
# The grid for view 1: 5 sliders, 3 values each (min, default, max-ish)
# -----------------------------------------------------------------------------

SLIDERS = {
    "ai_share":          [0.5, 0.7, 0.9],    # reliance on one system
    "switch_time":       [3, 7, 14],         # switching time (few providers)
    "repair_duration":   [5, 10, 21],        # repair time
    "fallback_capacity": [0.1, 0.3, 0.5],    # manual capacity (eroded skills)
    "tank_days":         [1.5, 2, 3],        # buffer size
}
VARIANT_KEYS = {"Main scenario": "few_eroded", "Diverse providers": "many_eroded",
                "Practiced fallbacks": "few_intact", "Reference": "many_intact"}
AI_STATE = {"silent": "faulty", "detected": "off", "fixed": "normal"}


GENERIC_UNIT = {   # "concepts, not milk": units shown in the interface
    "days of milk": "days of output",
    "kg per farm and day": "units of output per business and day",
    "farms": "businesses",
    "EUR per kg": "EUR per unit of output",
}


def r(x, n=3):
    return round(float(x), n)


def parameter_list():
    rows = []
    for pid, row in m.INPUTS.iterrows():
        label_en, label_de = CONCEPT_LABEL.get(pid, (row["label"], row["label"]))
        rows.append({
            "id": pid,
            "symbol": row["symbol"] if isinstance(row["symbol"], str) else None,
            "layer": LAYER.get(pid, "other"),
            "unit": GENERIC_UNIT.get(row["unit"], row["unit"]),
            "model_unit": row["unit"],
            "default": r(row["value"], 4),
            "range": None if row.isna()["min"] else [r(row["min"], 4), r(row["max"], 4)],
            "source": row["source"],
            "confidence": row["confidence"],
            "label": {"en": label_en, "de": label_de},
            "model_label": row["label"],
            "description": row["description"],
            "slider": pid in SLIDERS,
        })
    return rows


RESPONSES = {"shutdown": "switch_off", "keep": "keep_unchecked", "best": "keep_and_check"}


def summarize(table, p):
    """Summary figures of one run (damage = lost output + harm from wrong output)."""
    daily_value = p["milk_per_day"] * p["milk_price"]
    discarded = table["milk_discarded_kg"]
    first = table.loc[(discarded > 0) | (table["harm_eur"] > 0), "day"]
    fix_day = int(p["detection_day"] + p["repair_duration"])
    recovered = table.loc[(table["day"] >= fix_day) & (table["dairy_operability"] >= 0.99), "day"]
    return {
        "damage_eur": r(table["damage_eur"].sum(), 1),
        "lost_output_eur": r(table["lost_output_eur"].sum(), 1),
        "harm_eur": r(table["harm_eur"].sum(), 1),
        "damage_days_of_output": r(table["damage_eur"].sum() / daily_value, 2),
        "lost_output_days": r(table["lost_output_eur"].sum() / daily_value, 2),
        "harm_days": r(table["harm_eur"].sum() / daily_value, 2),
        "damage_kg": r(discarded.sum(), 1),
        "peak_gap": r(1 - table["dairy_operability"].min()),
        "first_loss_day": int(first.min()) if len(first) else None,
        "days_to_recovery": int(recovered.min()) if len(recovered) else None,
    }


def series(table, p, response):
    """Daily series as column arrays, in shares of normal daily output."""
    daily = p["milk_per_day"]
    daily_value = daily * p["milk_price"]
    state = []
    for ph in table["ai_phase"]:
        if ph == "silent":
            state.append("faulty")
        elif ph == "detected":
            state.append({"shutdown": "off", "keep": "faulty", "best": "faulty_checked"}[response])
        else:
            state.append("normal")
    return {
        "day": table["day"].tolist(),
        "capacity_share": [r(x) for x in table["dairy_operability"]],
        "collected_share": [r(x / daily) for x in table["milk_collected_kg"]],
        "discarded_share": [r(x / daily) for x in table["milk_discarded_kg"]],
        "buffer_level_days": [r(x / daily) for x in table["milk_stored_kg"]],
        "wrong_share": [r(x) for x in table["wrong_share"]],
        "harm_days": [r(x / daily_value) for x in table["harm_eur"]],
        "ai_state": state,
    }


def threshold_curve():
    rows = []
    for h in (0, 1, 3):
        for f in [round(x, 2) for x in np.linspace(0, 1, 21)]:
            p = m.make_parameters("few", "eroded")
            p["fallback_capacity"], p["harm_per_error"] = f, h
            rows.append({"harm_per_error": h, "fallback_capacity": f,
                         "threshold_simulated": r(m.threshold_simulated(p, "keep")),
                         "threshold_analytic": r(m.threshold_analytic(p))})
    return rows


def build():
    keys = list(SLIDERS)
    runs, comparisons, thresholds = [], [], []
    for i, combo in enumerate(itertools.product(*SLIDERS.values())):
        base = dict(m.BASE)
        values = dict(zip(keys, combo))
        base.update(values)
        grid_id = f"g{i:03d}"
        for response, rkey in RESPONSES.items():
            damages, days = {}, {}
            for name, setting in m.VARIANTS.items():
                p = m.make_parameters(setting["providers"], setting["skills"], base)
                table = m.run_model(p, response=response)
                vkey = VARIANT_KEYS[name]
                summ = summarize(table, p)
                damages[name], days[name] = summ["damage_eur"], summ["damage_days_of_output"]
                runs.append({
                    "run_id": f"{grid_id}_{vkey}_{rkey}",
                    "grid_id": grid_id, "response": rkey,
                    "variant": {"providers": setting["providers"], "skills": setting["skills"], "name": name},
                    "slider_values": values,
                    "effective_values": {k: r(p[k], 4) for k in
                                         ("fallback_capacity", "detection_day", "switch_share", "switch_time")},
                    "timeseries": series(table, p, response),
                    "summary": summ,
                })
                if response == "shutdown":
                    thresholds.append({
                        "grid_id": grid_id, "variant": vkey, "slider_values": values,
                        "tolerated_deterioration_simulated": r(m.threshold_simulated(p, "keep", tol=0.005)),
                        "tolerated_deterioration_analytic": r(m.threshold_analytic(p)),
                    })
            price = damages["Main scenario"] - damages["Reference"]
            breadth = damages["Practiced fallbacks"] - damages["Reference"]
            depth = damages["Diverse providers"] - damages["Reference"]
            price_d = days["Main scenario"] - days["Reference"]
            breadth_d = days["Practiced fallbacks"] - days["Reference"]
            depth_d = days["Diverse providers"] - days["Reference"]
            comparisons.append({
                "grid_id": grid_id, "response": rkey, "slider_values": values,
                "price_of_dependency_eur": r(price, 1), "breadth_eur": r(breadth, 1),
                "depth_eur": r(depth, 1), "interaction_eur": r(price - breadth - depth, 1),
                "price_of_dependency_days": r(price_d, 2), "breadth_days": r(breadth_d, 2),
                "depth_days": r(depth_d, 2), "interaction_days": r(price_d - breadth_d - depth_d, 2),
            })
    return {
        "format_version": "1.1",
        "model_version": MODEL_VERSION,
        "created": date.today().isoformat(),
        "sector": "dairy", "region": "BW", "country_file": m.COUNTRY_FILE,
        "trigger": "silent_failure",
        "responses": [{"key": v, "model_key": k} for k, v in RESPONSES.items()],
        "default_response": "switch_off",
        "harm_per_error": m.BASE["harm_per_error"],
        "days": m.SIM_DAYS,
        "caveat": {"en": "Illustrative: placeholder values, not a forecast.",
                   "de": "Illustrativ: Platzhalterwerte, keine Prognose."},
        "units": {"series": "shares of normal daily output; buffer and harm in days of output",
                  "damage_eur": "lost output plus harm from wrong output, per dependent business",
                  "comparisons": "measured from the reference case; *_eur in EUR per dependent business, *_days in days of that business's normal output",
                  "thresholds": "tolerated deterioration = share of wrong output at which switching off becomes cheaper than keeping the system unchecked"},
        "parameters": parameter_list(),
        "sliders": [{"id": k, "values": v} for k, v in SLIDERS.items()],
        "variants": [{"key": VARIANT_KEYS[n], "name": n, **s} for n, s in m.VARIANTS.items()],
        "runs": runs,
        "comparisons": comparisons,
        "thresholds": {"by_grid_point": thresholds, "curve": threshold_curve()},
        "measures": [],
    }


if __name__ == "__main__":
    OUT.mkdir(parents=True, exist_ok=True)
    data = build()
    path = OUT / "runs.json"
    path.write_text(json.dumps(data, ensure_ascii=False, separators=(",", ":")))
    print(f"{len(data['runs'])} runs, {len(data['comparisons'])} comparisons, "
          f"{len(data['thresholds']['by_grid_point'])} thresholds, "
          f"{path.stat().st_size / 1e6:.1f} MB -> {path}")
