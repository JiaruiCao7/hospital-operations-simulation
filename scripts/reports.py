"""Redraw the comparison chart and typeset the published clinic study."""

from pathlib import Path

import matplotlib.pyplot as plt
import pandas as pd

from render_report import render

out = Path("reports")
out.mkdir(exist_ok=True)
data = pd.read_csv("results/comparison.csv")
base = data[data.demand == 1].set_index("policy")
ink = "#163047"
teal = "#00756e"
rust = "#ac4e2a"
plt.rcParams.update(
    {
        "font.family": "DejaVu Sans",
        "text.color": ink,
        "svg.fonttype": "none",
        "svg.hashsalt": "clinic",
    }
)


def chart(ax):
    subset = base.loc[["Peak rule", "Move doctors", "Move both"]]
    for i, (name, row) in enumerate(subset.iterrows()):
        colour = teal if row.change < 0 else rust
        ax.plot([row.low, row.high], [i, i], lw=3, color=colour)
        ax.scatter(row.change, i, s=55, color=colour, zorder=3)
        ax.text(3, i, f"{row.change:+.2f}", va="center", weight="bold", color=colour)
    ax.axvline(0, color="#98a6ae", lw=1)
    ax.set(
        yticks=range(3),
        yticklabels=["Simple peak rule", "Move doctors only", "Move both teams"],
        xlim=(-9, 5),
        ylim=(-0.55, 2.55),
        xticks=range(-8, 4, 2),
    )
    ax.set_xlabel("Change in mean waiting time from fixed cover (minutes)", color=ink)
    ax.tick_params(length=0, pad=7, colors=ink)
    ax.spines[:].set_visible(False)
    ax.grid(axis="x", color="#e5ebee")
    ax.set_axisbelow(True)


fig, ax = plt.subplots(figsize=(8, 2.5), layout="constrained")
chart(ax)
fig.savefig("results/wait_change.svg", metadata={"Date": None})
plt.close(fig)

source = out / "technical_report.md"
render(source)
render(source, out / "operational_brief.pdf", brief=True)
