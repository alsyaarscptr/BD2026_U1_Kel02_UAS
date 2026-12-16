from pathlib import Path
import json

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch
import numpy as np
import pandas as pd
from sklearn.metrics import roc_curve, roc_auc_score

ROOT = Path(r"C:\Users\alsya\KULIAH\BIG DATA\Mini_Project")
FIG = ROOT / "reports" / "figures"
TABLES = ROOT / "reports" / "tables"
M = json.loads((TABLES / "baseline_metrics.json").read_text(encoding="utf-8"))

NAVY = "#0B1F3A"
TEAL = "#0F6E7A"
ORANGE = "#D96B4F"
GRAY = "#555F6D"
PURPLE = "#8172B2"


def pct(value, digits=2):
    return f"{value * 100:.{digits}f}".replace(".", ",")


pred = pd.read_parquet(
    ROOT / "dataset" / "processed" / "predictions_lr",
    columns=["label", "probability"],
)
y = pred["label"].astype(int).to_numpy()
score = np.array([float(v["values"][1]) for v in pred["probability"]])
fpr, tpr, _ = roc_curve(y, score)
auc_local = roc_auc_score(y, score)
print("local auc", auc_local, "reported", M["roc_auc"])

fig, ax = plt.subplots(figsize=(5.6, 4.2))
ax.plot(fpr, tpr, color=TEAL, lw=2.2, label=f"ROC-AUC = {pct(M['roc_auc'])}%")
ax.plot([0, 1], [0, 1], color="#8A94A6", lw=1.2, ls="--", label="Acak")
ax.set_xlim(0, 1)
ax.set_ylim(0, 1.02)
ax.set_xlabel("False Positive Rate")
ax.set_ylabel("True Positive Rate")
ax.set_title("Kurva ROC Baseline Logistic Regression")
ax.grid(alpha=0.25, ls=":")
ax.legend(loc="lower right", frameon=False)
fig.tight_layout()
fig.savefig(FIG / "07_roc_curve.png", dpi=200)
plt.close(fig)

fig, axes = plt.subplots(1, 3, figsize=(13.2, 4.2))
cm = np.array([[M["tn"], M["fp"]], [M["fn"], M["tp"]]])
axes[0].imshow(cm, cmap="Blues")
axes[0].set_xticks([0, 1], ["Prediksi 0", "Prediksi 1"])
axes[0].set_yticks([0, 1], ["Aktual 0", "Aktual 1"])
for i in range(2):
    for j in range(2):
        axes[0].text(
            j,
            i,
            f"{cm[i, j]:,}".replace(",", "."),
            ha="center",
            va="center",
            fontsize=11,
        )
axes[0].set_title("Confusion Matrix")
axes[0].set_xlabel("Prediksi")
axes[0].set_ylabel("Aktual")

axes[1].plot(fpr, tpr, color=TEAL, lw=2.2, label=f"ROC-AUC = {pct(M['roc_auc'])}%")
axes[1].plot([0, 1], [0, 1], color="#8A94A6", lw=1.2, ls="--", label="Acak")
axes[1].set_xlim(0, 1)
axes[1].set_ylim(0, 1.02)
axes[1].set_xlabel("False Positive Rate")
axes[1].set_ylabel("True Positive Rate")
axes[1].set_title("Kurva ROC")
axes[1].grid(alpha=0.25, ls=":")
axes[1].legend(loc="lower right", frameon=False, fontsize=9)

runs = M["train_time_runs_sec"]
bars = axes[2].bar(["1", "2", "3"], runs, color=PURPLE)
axes[2].set_title("Waktu Latih (3 Run)")
axes[2].set_xlabel("Run")
axes[2].set_ylabel("Detik")
for bar, value in zip(bars, runs):
    axes[2].text(
        bar.get_x() + bar.get_width() / 2,
        value,
        f"{value:.1f}",
        ha="center",
        va="bottom",
        fontsize=8,
    )
fig.tight_layout()
fig.savefig(FIG / "result_05_06_roc.png", dpi=200)
plt.close(fig)

fig, ax = plt.subplots(figsize=(8.0, 3.0))
ax.set_xlim(0, 1)
ax.set_ylim(0, 1)
ax.axis("off")


def box(x, y, w, h, color, header, detail, text_color="white"):
    patch = FancyBboxPatch(
        (x, y),
        w,
        h,
        boxstyle="round,pad=0.008,rounding_size=0.018",
        facecolor=color,
        edgecolor="white",
        linewidth=1.2,
    )
    ax.add_patch(patch)
    ax.text(
        x + w / 2,
        y + h - 0.055,
        header,
        ha="center",
        va="top",
        fontsize=12,
        fontweight="bold",
        color=text_color,
    )
    ax.text(
        x + w / 2,
        y + h / 2 - 0.025,
        detail,
        ha="center",
        va="center",
        fontsize=9.5,
        color=text_color,
        linespacing=1.3,
    )


box(0.015, 0.47, 0.22, 0.44, "#A9743F", "BRONZE", "CSV mentah\n101.766 x 50\nParquet + schema")
box(0.255, 0.47, 0.22, 0.44, "#7C8B99", "SILVER", "Bersihkan & validasi\n99.340 baris\n40 fitur")
box(0.495, 0.47, 0.22, 0.44, "#B8860B", "GOLD", "Split patient-level\n79.455 train\n19.885 test")
box(0.735, 0.47, 0.22, 0.44, TEAL, "MODEL", "LR baseline\n3 run\nmetrik test")
box(0.255, 0.045, 0.22, 0.27, "#B83A3A", "QUARANTINE", "2.426 baris\naudit alasan")

for x1, x2 in [(0.235, 0.255), (0.475, 0.495), (0.715, 0.735)]:
    ax.annotate(
        "",
        xy=(x2, 0.69),
        xytext=(x1, 0.69),
        arrowprops=dict(arrowstyle="-|>", color=NAVY, lw=1.8, shrinkA=0, shrinkB=0),
    )
ax.annotate(
    "",
    xy=(0.365, 0.315),
    xytext=(0.365, 0.47),
    arrowprops=dict(arrowstyle="-|>", color=NAVY, lw=1.8, shrinkA=0, shrinkB=0),
)
ax.text(0.375, 0.39, "baris tidak valid", ha="left", va="center", fontsize=7.5, color=GRAY)
fig.tight_layout(pad=0.1)
fig.savefig(FIG / "pipeline_diagram.png", dpi=220)
plt.close(fig)

print("written", FIG / "07_roc_curve.png")
print("written", FIG / "result_05_06_roc.png")
print("written", FIG / "pipeline_diagram.png")
