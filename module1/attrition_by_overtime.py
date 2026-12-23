import sqlite3
from contextlib import closing
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np
from matplotlib.colors import LinearSegmentedColormap
from matplotlib.patches import Patch

folder = Path(__file__).resolve().parent

# Read the number of employees and leavers in each group.
with closing(sqlite3.connect(folder.parent / "hr_project.db")) as conn:
    groups = conn.execute("""
        SELECT OverTime, SUM(AttritionFlag), COUNT(AttritionFlag)
        FROM employee
        WHERE OverTime IN ('Yes', 'No') AND AttritionFlag IS NOT NULL
        GROUP BY OverTime
        ORDER BY OverTime DESC
    """).fetchall()

titles = {"Yes": "Overtime", "No": "No overtime"}

# Define the two gradients from bottom to top.
coral = LinearSegmentedColormap.from_list("coral", ["#F8A595", "#F76E5E"])
teal = LinearSegmentedColormap.from_list("teal", ["#BEE3E6", "#2594B0"])
gradient = np.linspace(0, 1, 256).reshape(-1, 1)

fig, axes = plt.subplots(1, len(groups), figsize=(7, 4), squeeze=False)
fig.suptitle("Recorded Attrition by Overtime", fontsize=17, weight="bold")

for ax, (group, left, total) in zip(axes[0], groups):
    wedges, _ = ax.pie(
        [left, total - left],
        startangle=90,
        counterclock=False,
        wedgeprops={
            "width": 0.26,
            "edgecolor": "white",
            "facecolor": "none",
        },
    )

    # Clip each gradient to its part of the ring.
    for wedge, palette in zip(wedges, [coral, teal]):
        fill = ax.imshow(
            gradient,
            extent=(-1, 1, -1, 1),
            origin="lower",
            cmap=palette,
            aspect="equal",
            zorder=0,
        )
        fill.set_clip_path(wedge)

    ax.set_xlim(-1.25, 1.25)
    ax.set_ylim(-1.25, 1.25)
    ax.set_title(titles[group])
    ax.text(
        0, 0.12, f"{left / total:.2%}",
        ha="center", va="center", fontsize=23, weight="bold", color="#162F39",
    )
    ax.text(
        0, -0.22, f"{left:,} of {total:,} left",
        ha="center", va="center", fontsize=10, color="#162F39",
    )

fig.legend(
    handles=[
        Patch(color="#F76E5E", label="Left"),
        Patch(color="#76BECD", label="Did not leave"),
    ],
    loc="lower center",
    ncol=2,
    frameon=False,
)
fig.tight_layout(rect=(0, 0.10, 1, 0.91))

output = folder / "attrition_by_overtime_donut.png"
fig.savefig(output, dpi=200, bbox_inches="tight")
plt.close(fig)
print(f"Saved to {output}")