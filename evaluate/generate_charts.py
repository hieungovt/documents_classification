"""
evaluate/generate_charts.py
-----------------------------
Generates evaluation visualisation charts from metrics_report.json.
Saves PNGs to evaluate/charts/

Run:
    python evaluate/generate_charts.py
"""

import json
from pathlib import Path
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.patches as mpatches
import numpy as np

# ── Paths ──────────────────────────────────────────────────────────────────
BASE_DIR    = Path(__file__).parent
REPORT_PATH = BASE_DIR / "metrics_report.json"
OUT_DIR     = BASE_DIR / "charts"
OUT_DIR.mkdir(exist_ok=True)

# ── Load report ────────────────────────────────────────────────────────────
with open(REPORT_PATH, encoding="utf-8") as f:
    report = json.load(f)

clf   = report["classification"]
ret   = report["retrieval"]
cost  = report["latency_cost"]

categories  = clf["categories"]
rule_f1s    = [clf["rule_baseline"]["per_class"][c]["f1-score"] for c in categories]
ai_f1s      = [clf["ai_classify"]["per_class"][c]["f1-score"]  for c in categories]
rule_prec   = [clf["rule_baseline"]["per_class"][c]["precision"] for c in categories]
rule_rec    = [clf["rule_baseline"]["per_class"][c]["recall"]    for c in categories]
ai_prec     = [clf["ai_classify"]["per_class"][c]["precision"]   for c in categories]
ai_rec      = [clf["ai_classify"]["per_class"][c]["recall"]      for c in categories]

DARK_BG   = "#0f1117"
CARD_BG   = "#1a1d2e"
AI_COLOR  = "#6c63ff"
RULE_COLOR= "#ff6584"
ACC_COLOR = "#43e97b"
TEXT      = "#e8eaf6"
SUBTLE    = "#7986cb"

plt.rcParams.update({
    "figure.facecolor":  DARK_BG,
    "axes.facecolor":    CARD_BG,
    "axes.edgecolor":    SUBTLE,
    "axes.labelcolor":   TEXT,
    "xtick.color":       TEXT,
    "ytick.color":       TEXT,
    "text.color":        TEXT,
    "grid.color":        "#2d3155",
    "grid.linestyle":    "--",
    "grid.alpha":        0.5,
    "font.family":       "sans-serif",
})

# ──────────────────────────────────────────────────────────────────────────
# CHART 1: Weighted F1 comparison (bar)
# ──────────────────────────────────────────────────────────────────────────
fig, ax = plt.subplots(figsize=(7, 4.5))
fig.patch.set_facecolor(DARK_BG)

rule_w = clf["rule_baseline"]["f1_weighted"]
ai_w   = clf["ai_classify"]["f1_weighted"]

bars = ax.bar(["Rule Baseline", "AI (Snowflake Cortex)"],
              [rule_w, ai_w],
              color=[RULE_COLOR, AI_COLOR],
              width=0.45, zorder=3)

for bar, val in zip(bars, [rule_w, ai_w]):
    ax.text(bar.get_x() + bar.get_width()/2, bar.get_height() + 0.012,
            f"{val:.4f}", ha="center", va="bottom", fontsize=14, fontweight="bold", color=TEXT)

ax.axhline(ai_w, color=AI_COLOR, linewidth=0.8, linestyle=":", alpha=0.5)
ax.set_ylim(0, 1.08)
ax.set_ylabel("F1 Score (Weighted)", fontsize=11)
ax.set_title("Classification F1 — Rule Baseline vs Cortex AI\n(Live Snowflake evaluation, 200 tickets)",
             fontsize=12, pad=14, color=TEXT)
ax.yaxis.grid(True, zorder=0)
ax.set_axisbelow(True)
delta = ai_w - rule_w
ax.annotate(f"+{delta:.4f} improvement",
            xy=(1, ai_w), xytext=(0.5, ai_w - 0.12),
            arrowprops=dict(arrowstyle="->", color=ACC_COLOR, lw=1.5),
            fontsize=10, color=ACC_COLOR, ha="center")

plt.tight_layout()
plt.savefig(OUT_DIR / "f1_comparison.png", dpi=160, bbox_inches="tight")
plt.close()
print("✔  f1_comparison.png")

# ──────────────────────────────────────────────────────────────────────────
# CHART 2: Per-class F1 grouped bars
# ──────────────────────────────────────────────────────────────────────────
fig, ax = plt.subplots(figsize=(9, 5))
fig.patch.set_facecolor(DARK_BG)

x = np.arange(len(categories))
w = 0.35
rects1 = ax.bar(x - w/2, rule_f1s, w, label="Rule Baseline", color=RULE_COLOR, zorder=3, alpha=0.9)
rects2 = ax.bar(x + w/2, ai_f1s,   w, label="Cortex AI",     color=AI_COLOR,   zorder=3, alpha=0.9)

for bar in list(rects1) + list(rects2):
    ax.text(bar.get_x() + bar.get_width()/2, bar.get_height() + 0.01,
            f"{bar.get_height():.2f}", ha="center", va="bottom", fontsize=9, color=TEXT)

ax.set_xticks(x)
ax.set_xticklabels([c.replace("_", "\n") for c in categories], fontsize=10)
ax.set_ylim(0, 1.12)
ax.set_ylabel("F1 Score", fontsize=11)
ax.set_title("Per-Class F1 Score — Rule vs Cortex AI", fontsize=12, pad=12, color=TEXT)
ax.legend(fontsize=10, facecolor=CARD_BG, edgecolor=SUBTLE, labelcolor=TEXT)
ax.yaxis.grid(True, zorder=0)
ax.set_axisbelow(True)

plt.tight_layout()
plt.savefig(OUT_DIR / "per_class_f1.png", dpi=160, bbox_inches="tight")
plt.close()
print("✔  per_class_f1.png")

# ──────────────────────────────────────────────────────────────────────────
# CHART 3: Precision vs Recall scatter (AI only)
# ──────────────────────────────────────────────────────────────────────────
fig, ax = plt.subplots(figsize=(6, 5))
fig.patch.set_facecolor(DARK_BG)

colors_cat = ["#ff6b6b", "#ffd93d", "#6bcb77", "#4d96ff"]
for i, cat in enumerate(categories):
    ax.scatter(ai_prec[i], ai_rec[i], color=colors_cat[i], s=200, zorder=5)
    ax.annotate(cat.replace("_", "\n"), (ai_prec[i], ai_rec[i]),
                textcoords="offset points", xytext=(8, 4),
                fontsize=9, color=colors_cat[i])

ax.plot([0.85, 1.0], [0.85, 1.0], color=SUBTLE, linestyle="--", alpha=0.4, lw=1)
ax.set_xlim(0.84, 1.01)
ax.set_ylim(0.82, 1.01)
ax.set_xlabel("Precision", fontsize=11)
ax.set_ylabel("Recall", fontsize=11)
ax.set_title("Cortex AI — Precision vs Recall per Class\n(diagonal = perfect P/R balance)",
             fontsize=11, pad=12, color=TEXT)
ax.grid(True)
ax.set_axisbelow(True)

plt.tight_layout()
plt.savefig(OUT_DIR / "precision_recall.png", dpi=160, bbox_inches="tight")
plt.close()
print("✔  precision_recall.png")

# ──────────────────────────────────────────────────────────────────────────
# CHART 4: Answerable@5 donut
# ──────────────────────────────────────────────────────────────────────────
fig, ax = plt.subplots(figsize=(5, 5))
fig.patch.set_facecolor(DARK_BG)

hits   = ret["hits"]
misses = ret["n_queries"] - hits

wedge_props = dict(width=0.45, edgecolor=DARK_BG, linewidth=2)
ax.pie([hits, misses],
       labels=[f"Answered\n{hits}/{ret['n_queries']}", f"Missed\n{misses}/{ret['n_queries']}"],
       colors=[ACC_COLOR, "#3a3a5c"],
       autopct=lambda p: f"{p:.1f}%" if p > 5 else "",
       startangle=90,
       wedgeprops=wedge_props,
       textprops={"color": TEXT, "fontsize": 11})

ax.text(0, 0, f"{ret['answerable_at_5']:.0%}", ha="center", va="center",
        fontsize=26, fontweight="bold", color=ACC_COLOR)
ax.set_title("Retrieval Answerable@5\n30 evaluation queries", fontsize=12, pad=12, color=TEXT)

plt.tight_layout()
plt.savefig(OUT_DIR / "answerable_at5.png", dpi=160, bbox_inches="tight")
plt.close()
print("✔  answerable_at5.png")

# ──────────────────────────────────────────────────────────────────────────
# CHART 5: Cost scaling
# ──────────────────────────────────────────────────────────────────────────
fig, ax = plt.subplots(figsize=(7, 4))
fig.patch.set_facecolor(DARK_BG)

volumes    = [100, 500, 1_000, 5_000, 10_000, 50_000, 100_000]
cost_per_1k = cost["est_cost_per_1k_tickets"]
costs      = [v / 1000 * cost_per_1k for v in volumes]

ax.plot(volumes, costs, color=AI_COLOR, linewidth=2.5, marker="o", markersize=6, zorder=4)
ax.fill_between(volumes, costs, alpha=0.15, color=AI_COLOR)

for v, c in zip(volumes, costs):
    if v in [1_000, 10_000, 100_000]:
        ax.annotate(f"${c:.2f}", (v, c), textcoords="offset points",
                    xytext=(6, 6), fontsize=9, color=AI_COLOR)

ax.set_xscale("log")
ax.set_xlabel("Tickets processed", fontsize=11)
ax.set_ylabel("Estimated Cost (USD)", fontsize=11)
ax.set_title(f"Cortex AI Cost Scaling  (${cost_per_1k:.2f} per 1k tickets)",
             fontsize=12, pad=12, color=TEXT)
ax.grid(True)
ax.set_axisbelow(True)

plt.tight_layout()
plt.savefig(OUT_DIR / "cost_scaling.png", dpi=160, bbox_inches="tight")
plt.close()
print("✔  cost_scaling.png")

print(f"\nAll charts saved to {OUT_DIR}")
