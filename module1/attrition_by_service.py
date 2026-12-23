from pathlib import Path
import sqlite3
import numpy as np
import pandas as pd
import matplotlib.pyplot as plt
from matplotlib.colors import LinearSegmentedColormap

root = Path(__file__).resolve().parents[1]
conn = sqlite3.connect((root / "hr_project.db").as_uri() + "?mode=ro", uri=True)
try:
    df = pd.read_sql_query("SELECT YearsAtCompany, AttritionFlag FROM employee", conn)
finally:
    conn.close()
df = df.apply(pd.to_numeric)
df["ServiceGroup"] = pd.cut(df.YearsAtCompany, [-1, 2, 5, float("inf")],
                            labels=["0–2 years", "3–5 years", "6+ years"])
rates = df.groupby("ServiceGroup", observed=True)["AttritionFlag"].mean() * 100
x = np.arange(len(rates))
y = rates.to_numpy(dtype=float)
fig, ax = plt.subplots(figsize=(7, 4))
cmap = LinearSegmentedColormap.from_list("teal", ["#F1FAFA", "#45A4BC"])
gradient = ax.imshow(np.linspace(0, 1, 256)[:, None], origin="lower", aspect="auto",
                     extent=(0, x[-1], 0, max(y)), cmap=cmap, zorder=1)
area = ax.fill_between(x, 0, y, color="none")
gradient.set_clip_path(area.get_paths()[0], ax.transData)
ax.plot(x, y, color="#2594B0", marker="o", linewidth=2)
for i, rate in enumerate(y):
    ax.annotate(f"{rate:.2f}%", (i, rate), xytext=(0, 13 if i == 1 else 8),
                textcoords="offset points", ha="center", color="#173642")
ax.set_xticks(x, rates.index)
ax.set_xlim(-0.16, x[-1]+0.16)
ax.set_ylim(0, max(35, max(y)*1.17))
ax.set_title("Attrition by Years of Service", fontsize=20, fontweight="bold", color="#173642", pad=12)
ax.set_xlabel("Years of service")
ax.set_ylabel("Recorded attrition (%)")
ax.set_axisbelow(True)
ax.grid(axis="y", color="#E5EAF2")
fig.tight_layout()
for folder in [root / "assets", root / "module1" / "charts"]:
    folder.mkdir(exist_ok=True, parents=True)
    fig.savefig(folder / "attrition_by_service.png", dpi=300)
plt.show()
