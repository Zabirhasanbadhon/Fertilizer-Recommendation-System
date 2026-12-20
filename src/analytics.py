"""Matplotlib figures built from real dataset / history / metrics values.

Figures are created with ``matplotlib.figure.Figure`` (not pyplot) so they can
be embedded safely in Tkinter.
"""
from __future__ import annotations

from collections import Counter
from datetime import datetime

import numpy as np
from matplotlib.figure import Figure

from .config import FIELD_LABELS, TARGET

GREENS = ["#1B5E20", "#2E7D32", "#43A047", "#66BB6A", "#81C784", "#A5D6A7", "#C8E6C9"]
NPK_COLORS = {"Nitrogen": "#1B5E20", "Phosphorus": "#F9A825", "Potassium": "#6D4C41"}
NPK = ["Nitrogen", "Phosphorus", "Potassium"]


def _new(size=(7, 4)) -> tuple[Figure, object]:
    fig = Figure(figsize=size, dpi=100, layout="constrained", facecolor="white")
    return fig, fig.add_subplot(111)


def _empty(message: str, title: str = "") -> Figure:
    fig, ax = _new()
    ax.axis("off")
    ax.text(0.5, 0.5, message, ha="center", va="center", fontsize=11, color="#6B7C6B", wrap=True)
    if title:
        ax.set_title(title, fontweight="bold")
    return fig


def _bar_counts(series, title: str, xlabel: str, horizontal=False) -> Figure:
    counts = series.value_counts()
    fig, ax = _new()
    colors = [GREENS[i % len(GREENS)] for i in range(len(counts))]
    if horizontal:
        ax.barh(counts.index.astype(str)[::-1], counts.values[::-1], color=colors[::-1])
        ax.set_xlabel("Number of records")
        ax.set_ylabel(xlabel)
    else:
        ax.bar(counts.index.astype(str), counts.values, color=colors)
        ax.set_ylabel("Number of records")
        ax.set_xlabel(xlabel)
        ax.tick_params(axis="x", rotation=35)
    ax.set_title(title, fontweight="bold")
    ax.spines[["top", "right"]].set_visible(False)
    return fig


def fig_fertilizer_distribution(df) -> Figure:
    return _bar_counts(df[TARGET], "Fertilizer classes in the dataset", "Fertilizer")


def fig_crop_distribution(df) -> Figure:
    return _bar_counts(df["Crop Type"], "Crop types in the dataset", "Crop type", horizontal=True)


def fig_soil_distribution(df) -> Figure:
    return _bar_counts(df["Soil Type"], "Soil types in the dataset", "Soil type")


def fig_npk_by_fertilizer(df) -> Figure:
    means = df.groupby(TARGET)[NPK].mean()
    fig, ax = _new((8, 4.2))
    x = np.arange(len(means))
    w = 0.26
    for i, nutrient in enumerate(NPK):
        ax.bar(x + (i - 1) * w, means[nutrient], w, label=nutrient, color=NPK_COLORS[nutrient])
    ax.set_xticks(x, means.index.astype(str))
    ax.set_xlabel("Fertilizer class")
    ax.set_ylabel("Mean value in dataset (dataset units)")
    ax.set_title("Mean N, P and K of records per fertilizer class", fontweight="bold")
    ax.legend(frameon=False)
    ax.spines[["top", "right"]].set_visible(False)
    return fig


def fig_prediction_trend(history: list[dict]) -> Figure:
    if not history:
        return _empty("No predictions have been made yet.\nMake a recommendation to see trends.",
                      "Predictions over time")
    per_day = Counter(datetime.fromisoformat(r["timestamp"]).date() for r in history)
    days = sorted(per_day)
    fig, ax = _new()
    ax.plot([d.isoformat() for d in days], [per_day[d] for d in days],
            marker="o", color=GREENS[1], linewidth=2)
    ax.set_title("Predictions per day", fontweight="bold")
    ax.set_xlabel("Date")
    ax.set_ylabel("Number of predictions")
    ax.tick_params(axis="x", rotation=35)
    ax.yaxis.get_major_locator().set_params(integer=True)
    ax.spines[["top", "right"]].set_visible(False)
    return fig


def fig_model_comparison(metrics: dict) -> Figure:
    models = {n: m for n, m in metrics["models"].items() if "error" not in m}
    names = list(models)
    fig, ax = _new((8, 4.2))
    x = np.arange(len(names))
    w = 0.38
    ax.bar(x - w / 2, [models[n]["accuracy"] for n in names], w, label="Accuracy", color=GREENS[1])
    ax.bar(x + w / 2, [models[n]["f1_macro"] for n in names], w, label="Macro F1", color=GREENS[4])
    ax.set_xticks(x, names, rotation=25, ha="right")
    ax.set_ylim(0, 1.05)
    ax.set_ylabel("Score (held-out test set)")
    ax.set_title("Model comparison", fontweight="bold")
    ax.legend(frameon=False, loc="lower right")
    ax.spines[["top", "right"]].set_visible(False)
    return fig


def fig_confusion_matrix(cm, labels, title="Confusion matrix") -> Figure:
    cm = np.array(cm)
    fig, ax = _new((6, 5))
    im = ax.imshow(cm, cmap="Greens")
    ax.set_xticks(range(len(labels)), labels, rotation=45, ha="right")
    ax.set_yticks(range(len(labels)), labels)
    ax.set_xlabel("Predicted fertilizer")
    ax.set_ylabel("Actual fertilizer")
    ax.set_title(title, fontweight="bold")
    thresh = cm.max() / 2 if cm.size else 0
    for i in range(cm.shape[0]):
        for j in range(cm.shape[1]):
            ax.text(j, i, int(cm[i, j]), ha="center", va="center",
                    color="white" if cm[i, j] > thresh else "#1F2D1F")
    fig.colorbar(im, ax=ax, shrink=0.8)
    return fig


def fig_npk_measured(inputs: dict, df) -> Figure:
    """Measured NPK next to the dataset mean (context only, not a requirement)."""
    fig, ax = _new((6.5, 4))
    x = np.arange(3)
    w = 0.36
    measured = [inputs[n] for n in NPK]
    mean = [float(df[n].mean()) for n in NPK]
    ax.bar(x - w / 2, measured, w, label="Your measured value", color=[NPK_COLORS[n] for n in NPK])
    ax.bar(x + w / 2, mean, w, label="Dataset mean (for context)", color="#C8E6C9", edgecolor="#81C784")
    ax.set_xticks(x, [FIELD_LABELS[n] for n in NPK])
    ax.set_ylabel("Value (dataset units)")
    ax.set_title("Measured NPK values", fontweight="bold")
    ax.legend(frameon=False)
    ax.spines[["top", "right"]].set_visible(False)
    return fig
