"""
the socieTAI – Figures for the EA Forum essay, v4 (based on model version 0.3)
===============================================================================

Three figures in the socieTAI design, without numbers:
    0. Concept diagram: one pathway leads to both risks
    1. Interaction: each dependency alone vs. both together
    3. Shutdown dilemma: what switching off does to the dairy (left panel only)

Each figure is saved as PNG and SVG in results/essay_v4.
"""

import importlib.util
import re
from pathlib import Path

import numpy as np
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch, FancyArrowPatch

HERE = Path(__file__).parent
spec = importlib.util.spec_from_file_location("model", HERE / "silent_failure_model_v03.py")
m = importlib.util.module_from_spec(spec)
spec.loader.exec_module(m)

OUT = HERE.parent / "results" / "essay_v4"
PLUM, DARK, MID, LIGHT = "#741B47", "#434343", "#888888", "#999999"
FILL = "#F2F2F2"                                  # light grey box fill
FONT_STACK = "'Century Gothic', 'TeX Gyre Adventor', Avenir, Futura, Arial, sans-serif"

plt.rcParams.update({
    "font.family": "sans-serif",
    "font.sans-serif": ["Century Gothic", "TeX Gyre Adventor", "Avenir", "Futura", "Arial"],
    "svg.fonttype": "none",                       # keep text as text in the SVG
    "axes.edgecolor": LIGHT,
})


def save(fig, name):
    """Save as PNG and SVG; in the SVG, put Century Gothic first in the font list."""
    fig.savefig(OUT / f"{name}.png", dpi=200, facecolor="white")
    svg_path = OUT / f"{name}.svg"
    fig.savefig(svg_path, facecolor="white")
    text = svg_path.read_text()
    text = re.sub(r"font-family:[^;\"']*(;|\")", lambda mt: f"font-family:{FONT_STACK}{mt.group(1)}", text)
    text = re.sub(r'font-family="[^"]*"', f'font-family="{FONT_STACK}"', text)
    svg_path.write_text(text)
    plt.close(fig)


def header(fig, title, note):
    """Small wordmark, title, and a note at the bottom."""
    t = fig.text(0.05, 0.955, "the socieTAI", color=PLUM, fontsize=9)
    fig.canvas.draw()
    x = fig.transFigure.inverted().transform((t.get_window_extent().x1, 0))[0]
    fig.text(x, 0.955, " – an independent research project on societal preparedness",
             color=LIGHT, fontsize=9)
    fig.text(0.05, 0.895, title, color=LIGHT, fontsize=15, fontweight="bold")
    fig.text(0.05, 0.03, note, color=MID, fontsize=9, style="italic")


# -----------------------------------------------------------------------------
# Figure 0: concept diagram
# -----------------------------------------------------------------------------

def box(ax, x, y, w, h, title, lines, main=False):
    ax.add_patch(FancyBboxPatch((x, y), w, h, boxstyle="round,pad=0,rounding_size=1.6",
                                fc=PLUM if main else FILL, ec=PLUM if main else LIGHT,
                                lw=1.2 if main else 0.9))
    tc, lc = ("white", "white") if main else (DARK, MID)
    # Title and lines as one evenly spaced block, centered in the box
    step = 2.6
    rows = [title] + lines
    top = y + h / 2 + step * (len(rows) - 1) / 2
    for i, row in enumerate(rows):
        ax.text(x + w / 2, top - i * step - (0.4 if i else 0), row, ha="center", va="center",
                color=tc if i == 0 else lc,
                fontsize=(12.5 if main else 11) if i == 0 else 9.5,
                fontweight="bold" if i == 0 else "normal")


def arrow(ax, pts, color=LIGHT, dashed=False, both=False, lw=1.1):
    """Draw a polyline with an arrowhead at the end (and start if both)."""
    for i in range(len(pts) - 1):
        last, first = i == len(pts) - 2, i == 0
        style = "-|>" if last else "-"
        if both and first:
            style = "<|-|>" if last else "<|-"
        ax.add_patch(FancyArrowPatch(pts[i], pts[i + 1], arrowstyle=style,
                                     mutation_scale=11, color=color, lw=lw,
                                     ls=(0, (4, 3)) if dashed else "-",
                                     shrinkA=0, shrinkB=0))


def figure_concept():
    fig = plt.figure(figsize=(11, 9.6))
    ax = fig.add_axes([0.03, 0.07, 0.94, 0.78])
    ax.set_xlim(0, 100)
    ax.set_ylim(0, 100)
    ax.axis("off")

    # Boxes (x, y, w, h)
    box(ax, 18, 84, 34, 14, "Institutional failure",
        ["institutions can no longer respond", "measurable damage"], main=True)
    box(ax, 70, 85.5, 28, 11, "AI goes wrong, silently",
        ["unintended behavior", "or a flawed update"])
    box(ax, 2, 56, 30, 9, "Power concentration", ["leverage for AI controllers"])
    box(ax, 38, 56, 30, 9, "Gradual disempowerment", ["humans less able to act"])
    # Dependencies group outline
    ax.add_patch(FancyBboxPatch((0.5, 31.5), 69, 16, boxstyle="round,pad=0,rounding_size=1.6",
                                fc="none", ec=LIGHT, lw=0.8, ls=(0, (1.5, 3))))
    box(ax, 2, 33, 30, 13, "Provider dependence",
        ["few providers behind", "many AI systems"])
    box(ax, 38, 33, 30, 13, "Capability dependence",
        ["skills fade as", "AI takes over the work"])
    box(ax, 17, 13, 36, 9, "Dependence on AI", ["critical work runs on AI systems"])
    box(ax, 17, 0, 36, 9, "Pressure to adopt AI", ["economic and competitive"])

    # Arrows: driver -> root -> both dependencies
    arrow(ax, [(35, 9), (35, 13)])
    arrow(ax, [(35, 22), (35, 26.5), (17, 26.5), (17, 33)])
    arrow(ax, [(35, 26.5), (53, 26.5), (53, 33)])
    # reinforce
    arrow(ax, [(32, 39.5), (38, 39.5)], both=True)
    ax.text(35, 42.2, "reinforce", ha="center", color=MID, fontsize=9.5, style="italic")
    # dependencies feed the risks
    arrow(ax, [(17, 46), (17, 56)])
    arrow(ax, [(53, 46), (53, 56)])
    ax.text(18.2, 50.5, "feeds", color=MID, fontsize=9.5, style="italic")
    ax.text(54.2, 50.5, "feeds", color=MID, fontsize=9.5, style="italic")
    # both dependencies together -> institutional failure
    arrow(ax, [(69.5, 39.5), (76, 39.5), (76, 78), (46, 78), (46, 84)])
    ax.text(77.5, 58, "both together, when\nAI goes wrong", color=MID, fontsize=9.5,
            style="italic", va="center")
    # trigger -> institutional failure
    arrow(ax, [(70, 91), (52, 91)])
    # risks made visible and measurable in the failure (dashed)
    arrow(ax, [(17, 65), (17, 84)], dashed=True, color=MID)
    arrow(ax, [(53, 65), (53, 71.5), (40, 71.5), (40, 84)], dashed=True, color=MID)
    ax.text(18.5, 71, "made visible and\nmeasurable here", color=MID, fontsize=9.5,
            style="italic", va="center")

    header(fig, "One pathway leads to both risks, and a failure makes it measurable",
           "Solid arrows: what feeds what. Dashed arrows: where the risks become visible.")
    save(fig, "essay_v4_concept_diagram")


# -----------------------------------------------------------------------------
# Figure 1: interaction
# -----------------------------------------------------------------------------

def figure_interaction():
    parts = m.decompose(m.run_all_variants())
    breadth, depth, total = parts["breadth"], parts["depth"], parts["price"]
    fig, ax = plt.subplots(figsize=(10, 6.6))
    fig.subplots_adjust(top=0.80, bottom=0.17, left=0.08, right=0.97)

    xs = [0, 1, 2.5]
    ax.bar(xs[0], breadth, color=MID, width=0.62)
    ax.bar(xs[1], depth, color=MID, width=0.62)
    ax.bar(xs[2], total, color=PLUM, width=0.62)
    # Reference line: the two single effects added up
    ax.plot([xs[1] - 0.31, xs[2] + 0.31], [breadth + depth] * 2, color=DARK, lw=1,
            ls=(0, (4, 3)))
    ax.text(xs[2] + 0.38, breadth + depth, "the two\nadded up", color=DARK,
            fontsize=10, va="center")
    ax.text(xs[2] + 0.38, (breadth + depth + total) / 2, "extra damage\nfrom the\ncombination",
            color=PLUM, fontsize=10, va="center")
    ax.annotate("", xy=(xs[2] + 0.34, total), xytext=(xs[2] + 0.34, breadth + depth),
                arrowprops=dict(arrowstyle="<->", color=PLUM, lw=1))

    ax.set_xticks(xs)
    ax.set_xticklabels(["Few providers\nalone", "Eroded skills\nalone", "Both\ntogether"],
                       color=DARK, fontsize=11)
    ax.set_xlim(-0.55, 3.45)
    ax.set_ylim(0, total * 1.1)
    ax.set_yticks([])
    ax.set_ylabel("Extra damage compared with many providers and intact skills",
                  color=DARK, fontsize=10)
    for side in ("top", "right"):
        ax.spines[side].set_visible(False)
    ax.spines["left"].set_color(LIGHT)
    ax.spines["bottom"].set_color(LIGHT)
    ax.tick_params(length=0)
    header(fig, "Together, the two dependencies cause more than the sum",
           "Illustrative run of a rough simulation model: shows the mechanism, not the size of real damage.")
    save(fig, "essay_v4_fig1_interaction")


# -----------------------------------------------------------------------------
# Figure 3: the shutdown dilemma (left panel only)
# -----------------------------------------------------------------------------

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


def figure_shutdown():
    n = 25
    days = np.arange(n)
    p_eroded = m.make_parameters("few", "eroded")
    p_intact = m.make_parameters("few", "eroded")
    p_intact["fallback_capacity"] = p_intact["fallback_capacity_intact"]  # same detection day
    keep = daily_operability(p_eroded, keep=True)[:n]
    off_intact = daily_operability(p_intact)[:n]
    off_eroded = daily_operability(p_eroded)[:n]
    det = p_eroded["detection_day"]
    fix = det + p_eroded["repair_duration"]

    fig, ax = plt.subplots(figsize=(10, 6.6))
    fig.subplots_adjust(top=0.80, bottom=0.12, left=0.08, right=0.70)
    ax.axvspan(det - 0.5, fix - 0.5, color=LIGHT, alpha=0.15, lw=0)
    for x0, x1, label in [(-0.5, det - 0.5, "failure\nunnoticed"),
                          (det - 0.5, fix - 0.5, "failure known,\nrepair under way"),
                          (fix - 0.5, n - 0.5, "repaired,\nrecovering")]:
        ax.text((x0 + x1) / 2, 1.09, label, ha="center", va="center", color=MID,
                fontsize=9.5, style="italic")
    ax.axhline(1, color=LIGHT, lw=0.8, ls=":")
    ax.text(0, 1.015, "normal", color=MID, fontsize=9, va="bottom", style="italic")

    lines = [(keep, MID, (0, (4, 3)), 1.8, "keep the faulty system running", -0.015),
             (off_intact, DARK, "-", 1.8, "switch off, skilled staff", 0.015),
             (off_eroded, PLUM, "-", 2.6, "switch off, few skilled staff", 0.0)]
    for values, color, ls, lw, label, dy in lines:
        ax.step(days, values, where="mid", color=color, ls=ls, lw=lw)
    # Direct labels in the right margin, joined to their line at the same day
    label_day = 13
    for values, color, ls, lw, label, dy in lines:
        ax.annotate(label, xy=(label_day, values[label_day]),
                    xytext=(n + 0.6, values[label_day] + dy),
                    color=color, fontsize=10, va="center",
                    arrowprops=dict(arrowstyle="-", color=color, lw=0.6, ls=":"),
                    annotation_clip=False)

    ax.set_xlim(-0.5, n - 0.5)
    ax.set_ylim(0, 1.16)
    ax.set_xticks([])
    ax.set_yticks([])
    ax.set_xlabel("Time after the failure starts", color=DARK, fontsize=10)
    ax.set_ylabel("Share of its normal work the dairy still gets done", color=DARK, fontsize=10)
    for side in ("top", "right"):
        ax.spines[side].set_visible(False)
    ax.spines["left"].set_color(LIGHT)
    ax.spines["bottom"].set_color(LIGHT)
    header(fig, "Without fallback skills, switching off a faulty AI system becomes costly",
           "Illustrative run of a rough simulation model. Keeping the system running assumes its errors stay known and constant.")
    save(fig, "essay_v4_fig3_shutdown")


if __name__ == "__main__":
    OUT.mkdir(parents=True, exist_ok=True)
    figure_concept()
    figure_interaction()
    figure_shutdown()
    print("saved:", sorted(p.name for p in OUT.iterdir()))
