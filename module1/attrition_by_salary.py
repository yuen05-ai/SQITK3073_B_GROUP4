import sqlite3
from pathlib import Path

import matplotlib.pyplot as plt
import pandas as pd
from matplotlib.colors import LinearSegmentedColormap
from matplotlib.patches import Patch, Rectangle

folder = Path(__file__).resolve().parent
db_path = folder.parent / "hr_project.db"
output_path = folder / "attrition_by_salary_gradient.png"

# Read the employee counts from SQLite
conn = sqlite3.connect(db_path)
try:
    summary = pd.read_sql_query(
        """
        SELECT SUBSTR(TRIM(SalaryGroup), 1, 2) AS salary_group,
               SUM(CASE WHEN AttritionFlag = 1 THEN 1 ELSE 0 END) AS leavers,
               COUNT(*) AS total
        FROM employee
        WHERE AttritionFlag IN (0, 1)
          AND SUBSTR(TRIM(SalaryGroup), 1, 2) IN ('Q1', 'Q2', 'Q3', 'Q4')
        GROUP BY SUBSTR(TRIM(SalaryGroup), 1, 2)
        """,
        conn,
    ).set_index("salary_group")
finally:
    conn.close()

# Colours go from light to dark, left to right
coral = LinearSegmentedColormap.from_list("coral", ["#F8A595", "#F76E5E"])
teal = LinearSegmentedColormap.from_list("teal", ["#BEE3E6", "#2594B0"])
text_color = "#173442"

groups = [
    ("Q1", "Q1 Lowest"),
    ("Q2", "Q2"),
    ("Q3", "Q3"),
    ("Q4", "Q4 Highest"),
]

fig, axes = plt.subplots(1, 4, figsize=(10.8, 4.1))
fig.subplots_adjust(left=0.035, right=0.965, wspace=0.22, bottom=0.24, top=0.78)
fig.suptitle(
    "Attrition by Salary Group",
    fontsize=20, fontweight="bold", color=text_color, y=0.95,
)

for ax, (group, title) in zip(axes, groups):
    ax.set(xlim=(-0.18, 9.82), ylim=(-0.18, 9.82), aspect="equal")
    ax.set_title(title, fontsize=13, fontweight="bold", color=text_color)
    ax.axis("off")

    if group not in summary.index:
        ax.text(0.5, 0.5, "No data", transform=ax.transAxes, ha="center")
        continue

    leavers = int(summary.loc[group, "leavers"])
    total = int(summary.loc[group, "total"])
    rate = leavers / total * 100

    for square in range(100):
        x = square % 10
        y = square // 10
        palette = coral if square < round(rate) else teal
        ax.add_patch(
            Rectangle((x, y), 0.64, 0.64, facecolor=palette(x / 9), edgecolor="none")
        )

    ax.text(
        0.5, -0.08, f"{rate:.2f}%  ({leavers}/{total})",
        transform=ax.transAxes, ha="center", va="top",
        fontsize=12, color=text_color,
    )

fig.legend(
    handles=[
        Patch(color=coral(0.75), label="Left"),
        Patch(color=teal(0.65), label="Did not leave"),
    ],
    loc="lower center", bbox_to_anchor=(0.5, 0.092), ncol=2, frameon=False,
)
fig.text(
    0.5, 0.045, "Each square represents approximately 1 percentage point.",
    ha="center", fontsize=9, color="#526873",
)

fig.savefig(output_path, dpi=170, facecolor="white")
plt.close(fig)
print(f"Chart saved to: {output_path}")