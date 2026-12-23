import numpy as np
from matplotlib.colors import LinearSegmentedColormap
import json
import matplotlib.pyplot as plt
import requests
import pandas as pd
import sqlite3
from datetime import datetime
from pathlib import Path

# Set project folder paths
root = Path(__file__).resolve().parents[1]

raw_folder = root / "module4" / "raw_data"
chart_folder = root / "module4" / "charts"

raw_folder.mkdir(parents=True, exist_ok=True)
chart_folder.mkdir(parents=True, exist_ok=True)

# Store raw API responses
raw_data = {}
# Step 1: Define World Bank API indicators

indicators = {
    "inflation_rate": "FP.CPI.TOTL.ZG",
    "gdp_growth": "NY.GDP.MKTP.KD.ZG"
}

country = "MYS"
start_year = 2010
end_year = datetime.now().year

# Store retrieved datasets
datasets = []

# Step 2: Retrieve data from World Bank API

for name, code in indicators.items():

    url = (
        f"https://api.worldbank.org/v2/"
        f"country/{country}/indicator/{code}"
    )

    params = {
        "format": "json",
        "date": f"{start_year}:{end_year}",
        "per_page": 100
    }

    print(f"Connecting to World Bank API: {name}...")

    for attempt in range(3):

        try:
            response = requests.get(
                url,
                params=params,
                timeout=(10, 60)
            )

            response.raise_for_status()
            break

        except requests.exceptions.Timeout:

            print(f"Attempt {attempt + 1} timed out.")

            if attempt == 2:
                raise SystemExit(
                    "API connection failed after 3 attempts."
                )

    print(name, "Status Code:", response.status_code)

    response.raise_for_status()

    # Step 3: Convert JSON into Python data
    data = response.json()
    raw_data[name] = data

    if len(data) < 2 or not data[1]:
        raise ValueError(f"No data returned for {name}")

    # Step 4: Extract relevant records
    records = []

    for item in data[1]:

        records.append({
            "year": int(item["date"]),
            name: item["value"]
        })

    # Step 5: Convert into DataFrame
    indicator_df = pd.DataFrame(records)

    datasets.append(indicator_df)

# Save raw World Bank API data

json_path = raw_folder / "worldbank_raw.json"

with open(json_path, "w", encoding="utf-8") as file:
    json.dump(raw_data, file, indent=4, ensure_ascii=False)

print("World Bank JSON saved successfully.")

# Step 6: Merge datasets by year

df = pd.merge(
    datasets[0],
    datasets[1],
    on="year",
    how="outer",
    validate="one_to_one"
)

# Step 7: Data cleaning and validation

# Convert columns into numeric format
df["year"] = pd.to_numeric(df["year"], errors="coerce")

df["inflation_rate"] = pd.to_numeric(
    df["inflation_rate"], errors="coerce"
)

df["gdp_growth"] = pd.to_numeric(
    df["gdp_growth"], errors="coerce"
)

# Remove duplicate records
df = df.drop_duplicates()

# Check missing or invalid values
if df.isnull().any().any():
    raise ValueError("Missing or invalid values detected.")

# Check duplicate years
if df["year"].duplicated().any():
    raise ValueError("Duplicate years detected.")

# Check valid year range
if not df["year"].between(start_year, end_year).all():
    raise ValueError("Invalid year detected.")

# Convert year into integer
df["year"] = df["year"].astype(int)

# Sort data by year
df = df.sort_values("year").reset_index(drop=True)

# Step 8: Display dataset information

print("\n===== DATASET INFORMATION =====")

print("Total Records:", len(df))
print("Total Columns:", len(df.columns))
print("Start Year:", df["year"].min())
print("End Year:", df["year"].max())

# Step 9: Display economic indicators

print("\n===== ECONOMIC INDICATORS =====")

print(df.round(2).to_string(index=False))

# Step 10: Check missing values

print("\n===== MISSING VALUES =====")

print(df.isnull().sum())

# Step 11: Check duplicate years

print("\n===== DUPLICATE YEARS =====")

print(df["year"].duplicated().sum())

# Step 12: Check data types

print("\n===== DATA TYPES =====")

print(df.dtypes)

# Step 13: Confirm data cleaning

print("\nData cleaning completed successfully.")

# Step 14: Connect to SQLite database

db_path = root / "hr_project.db"

if not db_path.exists():
    raise FileNotFoundError("Database not found.")

conn = sqlite3.connect(db_path)

try:
    conn.execute("BEGIN")

    # Step 15: Create economic indicators table

    conn.execute("""
        CREATE TABLE IF NOT EXISTS economic_indicators (
            year INTEGER PRIMARY KEY,
            inflation_rate REAL NOT NULL,
            gdp_growth REAL NOT NULL
        )
    """)

    # Check existing years before updating
    old_years = {
        row[0] for row in conn.execute(
            "SELECT year FROM economic_indicators"
        )
    }

    if df.empty or not old_years.issubset(set(df["year"])):
        raise ValueError("Incomplete API data. Update cancelled.")

    # Step 16: Update economic indicators

    conn.execute("DELETE FROM economic_indicators")

    conn.executemany("""
        INSERT INTO economic_indicators
        (year, inflation_rate, gdp_growth)
        VALUES (?, ?, ?)
    """, df.itertuples(index=False, name=None))

    # Step 17: Verify database records

    economic_count = conn.execute(
        "SELECT COUNT(*) FROM economic_indicators"
    ).fetchone()[0]

    labour_count = conn.execute(
        "SELECT COUNT(*) FROM labour_market"
    ).fetchone()[0]

    employee_count = conn.execute(
        "SELECT COUNT(*) FROM employee"
    ).fetchone()[0]

    if economic_count != len(df):
        raise ValueError("Record count does not match.")

    conn.commit()

    print("\n===== DATABASE INFORMATION =====")
    print("Database:", db_path.name)
    print("Economic Indicator Records:", economic_count)
    print("Labour Market Records:", labour_count)
    print("Employee Records:", employee_count)

    print("\nDatabase updated successfully.")

except Exception:
    conn.rollback()
    print("Update failed. Original data retained.")
    raise

finally:
    conn.close()

# Step 18: Generate economic indicator charts

def create_chart(column, title, ylabel, color, filename):

    fig, ax = plt.subplots(figsize=(9, 5))
    years = df["year"]
    values = df[column]

    # Gradient bar chart

    if column == "inflation_rate":
        light_color = "#B19AEF"
        dark_color = "#7955D9"
    else:
        light_color = "#79C3CE"
        dark_color = "#2594B0"

    # Gradient for positive values
    positive_cmap = LinearSegmentedColormap.from_list(
        "positive_gradient",
        [light_color, dark_color]
    )

    # Gradient for negative values
    negative_cmap = LinearSegmentedColormap.from_list(
        "negative_gradient",
        ["#FA705F", "#FFA294"]
    )

    # Create gradient
    gradient = np.linspace(0, 1, 256).reshape(-1, 1)

    bar_width = 0.65

    # Draw individual gradient bars
    for year, value in zip(years, values):

        if value > 0:
            bottom = 0
            top = value
            cmap = positive_cmap

        elif value < 0:
            bottom = value
            top = 0
            cmap = negative_cmap

        else:
            continue

        ax.imshow(
            gradient,
            extent=[
                year - bar_width / 2,
                year + bar_width / 2,
                bottom,
                top
            ],
            origin="lower",
            aspect="auto",
            cmap=cmap,
            interpolation="bicubic",
            zorder=3
        )

    # Adjust horizontal spacing
    ax.set_xlim(
        years.min() - 0.8,
        years.max() + 0.8
    )

    # Percentage labels
    for year, value in zip(years, values):
        ax.annotate(
            f"{value:.2f}%",
            (year, value),
            textcoords="offset points",
            xytext=(0, 9 if value >= 0 else -16),
            ha="center",
            fontsize=8,
            color="#173642",
            zorder=5
        )

    # Chart title
    ax.set_title(
        title,
        fontsize=20,
        fontweight="bold",
        color="#173642",
        pad=20
    )

    ax.set_xlabel("Year", fontsize=12)
    ax.set_ylabel(ylabel, fontsize=12)

    ax.set_xticks(years)

    ax.set_ylim(
        min(0, values.min()) - 1.2,
        max(0, values.max()) + 1.2
    )

    # Zero reference line
    ax.axhline(
        0,
        color="#94A3B8",
        linewidth=1
    )

    # Chart styling
    ax.set_axisbelow(True)
    ax.grid(axis="y", color="#E5EAF2")

    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)

    ax.spines["left"].set_color("#CBD5E1")
    ax.spines["bottom"].set_visible(False)

    ax.tick_params(
        axis="both",
        colors="#475569",
        labelsize=9
    )

    # Data source
    fig.text(
        0.08, 0.02,
        "Source: World Bank, World Development Indicators",
        fontsize=9,
        color="#64748B"
    )

    fig.tight_layout(rect=[0, 0.06, 1, 1])

    # Save PNG
    fig.savefig(
        chart_folder / filename,
        dpi=300,
        bbox_inches="tight",
        facecolor="white"
    )

    plt.close(fig)

    print(filename, "saved successfully.")


# Chart 1: Inflation Rate
create_chart(
    "inflation_rate",
    "Malaysia Inflation Rate",
    "Inflation Rate (%)",
    "#7955D9",
    "inflation_rate.png"
)

# Chart 2: GDP Growth
create_chart(
    "gdp_growth",
    "Malaysia GDP Growth Rate",
    "GDP Growth (%)",
    "#2594B0",
    "gdp_growth.png"
)