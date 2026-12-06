"""Figures for the notebook and the report."""
import matplotlib.pyplot as plt
import numpy as np

BLUE, ORANGE, GREEN, GREY = "#257de0", "#f47230", "#00b894", "#b4b4b4"


def plot_table3(res, paper, path=None):
    """Bar chart: AUC of LR, TLR and GNN, the report next to ours (mean and std over the seeds)."""
    methods = ["LR", "TLR", "GNN"]
    ours, err = res[methods].mean(), res[methods].std()
    x, w = np.arange(len(methods)), 0.38

    fig, ax = plt.subplots(figsize=(6, 3.6))
    ax.bar(x - w / 2, [paper[m] for m in methods], w, label="Report (2019)", color=GREY, edgecolor="white")
    ax.bar(x + w / 2, ours, w, yerr=err, capsize=3, label=f"Ours, mean of {len(res)} seeds",
           color=BLUE, edgecolor="white")
    for xi, v in zip(x - w / 2, [paper[m] for m in methods]):
        ax.text(xi, v + 0.012, f"{v:.3f}", ha="center", fontsize=8)
    for xi, v in zip(x + w / 2, ours):
        ax.text(xi, v + 0.012, f"{v:.3f}", ha="center", fontsize=8)
    ax.axhline(0.5, color="gray", lw=0.8, ls="--")
    ax.text(1.005, 0.5, "chance", transform=ax.get_yaxis_transform(), va="center", fontsize=8, color="gray")
    ax.set_xticks(x, methods)
    ax.set_ylim(0, 1.1)
    ax.set_ylabel("AUC")
    ax.set_title("Table 3 on itwiki (test: new links 2017 → 2018)")
    ax.spines[["top", "right"]].set_visible(False)
    ax.legend(frameon=False, loc="upper center", ncols=2, bbox_to_anchor=(0.5, -0.1))
    fig.tight_layout()
    if path:
        fig.savefig(path, dpi=150)
    plt.show()


def plot_training_curves(histories):
    """Validation AUC per epoch of the GNN, one line per seed."""
    fig, ax = plt.subplots(figsize=(5.5, 3))
    for (seed, h), color in zip(histories.items(), [BLUE, ORANGE, GREEN]):
        ax.plot(h["epoch"], h["val AUC"], marker="o", ms=4, color=color, label=f"seed {seed}")
    ax.set_xlabel("epoch")
    ax.set_ylabel("validation AUC")
    ax.xaxis.get_major_locator().set_params(integer=True)
    ax.spines[["top", "right"]].set_visible(False)
    ax.legend(frameon=False)
    fig.tight_layout()
    plt.show()
