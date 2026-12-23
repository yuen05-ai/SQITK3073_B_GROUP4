import sqlite3
from pathlib import Path

import matplotlib.pyplot as plt
import pandas as pd

# Read department and attrition data from SQLite.
db_path = Path(__file__).resolve().parent.parent / "hr_project.db"
conn = sqlite3.connect(db_path)
df = pd.read_sql_query("SELECT Department, AttritionFlag FROM employee", conn)
conn.close()

# Calculate the attrition percentage for each department.
rates = df.groupby("Department")["AttritionFlag"].mean() * 100
rates = rates.sort_values()

# Draw and save the chart.
from matplotlib.colors import LinearSegmentedColormap

rates = rates.sort_values(ascending=False)

# Gradient from light cyan at the bottom to deep teal at the top.
gradient = LinearSegmentedColormap.from_list("teal", ["#BEE3E6", "#2594B0"])

fig, ax = plt.subplots(figsize=(7, 4))

for x, rate in enumerate(rates):
    ax.imshow(
        [[0], [1]],
        extent=(x - 0.28, x + 0.28, 0, rate),
        origin="lower",
        aspect="auto",
        cmap=gradient,
        interpolation="bilinear",
    )
    ax.text(x, rate + 0.5, f"{rate:.2f}%", ha="center", va="bottom")

ax.set_xticks(range(len(rates)), rates.index)
ax.set_xlim(-0.5, len(rates) - 0.5)
ax.set_ylim(0, rates.max() + 4)
ax.set_title(
    "Attrition by Department",
    fontsize=20,
    fontweight="bold",
    color="#173442",
    pad=14,
)
ax.set_ylabel("Recorded attrition (%)")

output_path = Path(__file__).with_name("attrition_by_department.png")
fig.savefig(output_path, dpi=200, bbox_inches="tight")
plt.close(fig)
print("Chart saved to:", output_path)