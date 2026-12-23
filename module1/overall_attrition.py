import sqlite3
from pathlib import Path

import matplotlib.pyplot as plt
from matplotlib.colors import LinearSegmentedColormap
from matplotlib.patches import Patch, Rectangle

folder = Path(__file__).resolve().parent
db_path = folder.parent / "hr_project.db"
output_path = folder / "overall_attrition_waffle.png"

if not db_path.is_file():
    raise FileNotFoundError(f"Database not found: {db_path}")

# Count employees with a valid attrition status
conn = sqlite3.connect(db_path)
try:
    total, leavers = conn.execute(
        """
        SELECT COUNT(*),
               COUNT(CASE WHEN AttritionFlag = 1 THEN 1 END)
        FROM employee
        WHERE AttritionFlag IN (0, 1)
        """
    ).fetchone()
finally:
    conn.close()

if total == 0:
    raise ValueError("No employee records with a valid AttritionFlag.")

stayed = total - leavers
rate = leavers / total * 100
left_squares = round(rate)

# Light-to-dark gradients
coral = LinearSegmentedColormap.from_list("coral", ["#F8A595", "#F76E5E"])
teal = LinearSegmentedColormap.from_list("teal", ["#BEE3E6", "#2594B0"])
text_color = "#173442"

fig, ax = plt.subplots(figsize=(5.6, 6))
fig.subplots_adjust(top=0.85, bottom=0.19)
fig.suptitle("Overall Employee Attrition", fontsize=19,
             fontweight="bold", color=text_color, y=0.96)
ax.set_title(f"{rate:.2f}% attrition rate", fontsize=15,
             color=text_color, pad=12)

# Draw 100 squares, starting at the bottom left
for square in range(100):
    x = square % 10
    y = square // 10
    palette = coral if square < left_squares else teal

    ax.add_patch(
        Rectangle((x, y), 0.8, 0.8, facecolor=palette(x / 9), edgecolor="none")
    )

ax.set(xlim=(-0.1, 9.9), ylim=(-0.1, 9.9), aspect="equal")
ax.axis("off")

fig.legend(
    handles=[
        Patch(facecolor=coral(0.75), label=f"Left: {leavers:,} ({rate:.2f}%)"),
        Patch(facecolor=teal(0.65), label=f"Stayed: {stayed:,} ({100 - rate:.2f}%)"),
    ],
    loc="lower center",
    bbox_to_anchor=(0.5, 0.085),
    ncol=2,
    frameon=False,
)
fig.text(0.5, 0.05, "Each square represents approximately 1 percentage point.",
         ha="center", fontsize=9, color="#526873")

fig.savefig(output_path, dpi=180, facecolor="white")
plt.close(fig)
print(f"Chart saved to: {output_path}")