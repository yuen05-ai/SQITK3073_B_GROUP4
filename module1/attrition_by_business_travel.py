import sqlite3
from contextlib import closing
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from matplotlib.colors import LinearSegmentedColormap

folder = Path(__file__).resolve().parent

with closing(sqlite3.connect(folder.parent / "hr_project.db")) as conn:
    df = pd.read_sql_query(
        "SELECT BusinessTravel FROM employee WHERE AttritionFlag = 1",
        conn,
    )

counts = df["BusinessTravel"].value_counts()
labels = [f"{group} ({count})" for group, count in counts.items()]

palettes = {
    "Some Travel": ["#BEE3E6", "#2594B0"],
    "Frequent Traveller": ["#F8A595", "#F76E5E"],
    "No Travel": ["#F3F3F3", "#FBD4B5"],
}

fig, ax = plt.subplots(figsize=(8, 5))
wedges, _, _ = ax.pie(
    counts,
    labels=labels,
    autopct="%.2f%%",
    pctdistance=0.78,
    startangle=90,
    wedgeprops={"width": 0.42, "edgecolor": "white", "facecolor": "none"},
)

# Fill each segment with a vertical gradient.
gradient = np.linspace(0, 1, 256).reshape(-1, 1)
for group, wedge in zip(counts.index, wedges):
    cmap = LinearSegmentedColormap.from_list(group, palettes[group])
    fill = ax.imshow(
        gradient,
        extent=(-1, 1, -1, 1),
        origin="lower",
        cmap=cmap,
        zorder=0,
    )
    fill.set_clip_path(wedge)

ax.set_xlim(-1.25, 1.25)
ax.set_ylim(-1.25, 1.25)
ax.text(0, 0, f"{counts.sum()}\nRecorded Leavers", ha="center", va="center")
ax.set_title("Recorded Leavers by Business Travel")

output_path = folder / "attrition_by_business_travel.png"
fig.savefig(output_path, dpi=200, bbox_inches="tight")
plt.close(fig)
print("Chart saved to:", output_path)