import numpy as np
from matplotlib.colors import LinearSegmentedColormap
from matplotlib.colors import to_rgba
import requests
import pandas as pd
import sqlite3
from pathlib import Path
import json
import matplotlib.pyplot as plt
import matplotlib.dates as mdates

# Set project folder paths

root = Path(__file__).resolve().parents[1]

raw_folder = root / "module4" / "raw_data"
chart_folder = root / "module4" / "charts"

raw_folder.mkdir(parents=True, exist_ok=True)
chart_folder.mkdir(parents=True, exist_ok=True)

# Step 1: Connect to OpenDOSM API
url = "https://api.data.gov.my/data-catalogue"

params = {
    "id": "lfs_month",
    "limit": 1000
}

response = requests.get(url, params=params, timeout=30)

# Step 2: Check API response
print("Status Code:", response.status_code)

if response.status_code == 200:

    # Step 3: Convert JSON into DataFrame
    data = response.json()
    # Save raw OpenDOSM data as JSON

    json_path = raw_folder / "opendosm_raw.json"

    with open(json_path, "w", encoding="utf-8") as file:
        json.dump(data, file, indent=4, ensure_ascii=False)

    print("OpenDOSM JSON saved successfully.")
    df = pd.DataFrame(data)

    # Step 4: Select relevant columns
    df = df[[
        "date",
        "u_rate",
        "p_rate",
        "lf_employed",
        "lf_unemployed"
    ]]

    # Step 5: Data cleaning and transformation

    # Convert date into datetime format
    df["date"] = pd.to_datetime(df["date"], errors="coerce")

    # Convert indicators into numeric format
    numeric_columns = [
        "u_rate",
        "p_rate",
        "lf_employed",
        "lf_unemployed"
    ]

    for col in numeric_columns:
        df[col] = pd.to_numeric(df[col], errors="coerce")

    # Remove duplicate records
    df = df.drop_duplicates()

    # Check invalid or missing values
    if df.isnull().any().any():
        raise ValueError("Missing or invalid values detected.")

    # Check duplicate dates
    if df["date"].duplicated().any():
        raise ValueError("Duplicate dates detected.")

    # Check percentage range
    for col in ["u_rate", "p_rate"]:
        if not df[col].between(0, 100).all():
            raise ValueError("Invalid percentage detected.")

    # Check employment values
    if (df[["lf_employed", "lf_unemployed"]] < 0).any().any():
        raise ValueError("Negative employment values detected.")

    # Step 6: Sort data by date
    df = df.sort_values("date").reset_index(drop=True)

    # Step 7: Display dataset information
    print("\n===== DATASET INFORMATION =====")
    print("Total Records:", len(df))
    print("Total Columns:", len(df.columns))
    print("Start Date:", df["date"].min())
    print("End Date:", df["date"].max())

    # Step 8: Display latest 12 months
    print("\n===== LATEST 12 MONTHS =====")
    print(df.tail(12).to_string(index=False))

    # Step 9: Check missing values
    print("\n===== MISSING VALUES =====")
    print(df.isnull().sum())

    # Step 10: Check duplicate dates
    print("\n===== DUPLICATE DATES =====")
    print(df["date"].duplicated().sum())
    # Step 11: Display data types
    print("\n===== DATA TYPES =====")
    print(df.dtypes)

    print("\nData cleaning completed successfully.")

    # Step 12: Connect to SQLite database
    db_path = root / "hr_project.db"

    if not db_path.exists():
        raise FileNotFoundError("Database not found.")

    # Prepare data for SQLite
    db_df = df.copy()
    db_df["date"] = db_df["date"].dt.strftime("%Y-%m-%d")

    conn = sqlite3.connect(db_path)

    try:
        conn.execute("BEGIN")

        # Check existing records
        old_dates = {
            row[0] for row in conn.execute(
                "SELECT date FROM labour_market"
            )
        }

        if db_df.empty or not old_dates.issubset(set(db_df["date"])):
            raise ValueError("Incomplete API data. Update cancelled.")

        # Step 13: Add new columns if needed
        columns = [
            row[1] for row in conn.execute(
                "PRAGMA table_info(labour_market)"
            )
        ]

        if "lf_employed" not in columns:
            conn.execute(
                "ALTER TABLE labour_market ADD COLUMN lf_employed REAL"
            )

        if "lf_unemployed" not in columns:
            conn.execute(
                "ALTER TABLE labour_market ADD COLUMN lf_unemployed REAL"
            )

        # Step 14: Update labour market data
        conn.execute("DELETE FROM labour_market")

        conn.executemany("""
            INSERT INTO labour_market
            (date, u_rate, p_rate, lf_employed, lf_unemployed)
            VALUES (?, ?, ?, ?, ?)
        """, db_df.itertuples(index=False, name=None))

        # Step 15: Verify stored records
        labour_count = conn.execute(
            "SELECT COUNT(*) FROM labour_market"
        ).fetchone()[0]

        employee_count = conn.execute(
            "SELECT COUNT(*) FROM employee"
        ).fetchone()[0]

        if labour_count != len(db_df):
            raise ValueError("Record count does not match.")

        conn.commit()

        print("\n===== DATABASE INFORMATION =====")
        print("Database:", db_path.name)
        print("Labour Market Records:", labour_count)
        print("Employee Records:", employee_count)

        print("\nDatabase updated successfully.")

    except Exception:
        conn.rollback()
        print("Update failed. Original data retained.")
        raise

    finally:
        conn.close()

    # Step 16: Generate static charts

    latest = df.copy().reset_index(drop=True)


    def create_chart(column, title, ylabel, color, filename):

        fig, ax = plt.subplots(figsize=(13, 6))

        dates = latest["date"]
        # OpenDOSM reports headcounts in thousands.
        count = column in ("lf_employed", "lf_unemployed")
        values = latest[column] / 1000 if column == "lf_employed" else latest[column]
        span = max(float(values.max() - values.min()), 0.01)
        lower = values.min() - (0.16 * span if count else 0.6)
        upper_pad = 0.25 * span if count else (0.9 if column == "u_rate" else 1.8)

        def format_value(v):
            if column == "lf_employed":
                return f"{v:.2f}M"
            if column == "lf_unemployed":
                return f"{v:.1f}K"
            return f"{v:.1f}%"

        # Select the last available month of each year
        yearly_points = latest.groupby(
            latest["date"].dt.year
        ).tail(1)

        # Include the first month as the starting point
        yearly_points = pd.concat([
            latest.head(1),
            yearly_points
        ]).drop_duplicates(subset="date")
        # Draw monthly trend line
        ax.plot(
            dates,
            values,
            color=color,
            linewidth=2.5,
            zorder=3
        )

        # Gradient Area Fill
        bottom = values.min() - (span * 0.05 if count else 0.2)

        # Create gradient colour
        cmap = LinearSegmentedColormap.from_list(
            "gradient",
            [
                to_rgba(color, 0.02),
                to_rgba(color, 0.18),
                to_rgba(color, 0.35)
            ]
        )

        # Generate vertical gradient
        gradient = np.linspace(0, 1, 256).reshape(-1, 1)

        # Convert dates into numeric format
        x = mdates.date2num(dates.to_numpy())

        # Draw gradient background
        gradient_image = ax.imshow(
            gradient,
            extent=[
                x.min(),
                x.max(),
                bottom,
                values.max()
            ],
            origin="lower",
            aspect="auto",
            cmap=cmap,
            interpolation="bicubic",
            zorder=1
        )

        # Limit gradient to the area below the line
        area = ax.fill_between(
            x,
            values.to_numpy(),
            bottom,
            color="none"
        )

        gradient_image.set_clip_path(
            area.get_paths()[0],
            ax.transData
        )

        # Display one percentage label per year
        for idx in yearly_points.index:
            # Skip the peak point to avoid duplicate labels
            if idx == values[values == values.max()].index[-1]:
                continue

            date = dates.loc[idx]
            value = values.loc[idx]

            # Check nearby data points
            nearby = values.iloc[
                max(0, idx - 3):min(len(values), idx + 4)
            ]

            # Choose the side with less obstruction
            upper_gap = nearby.max() - value
            lower_gap = value - nearby.min()

            if column == "lf_employed" and abs(idx - values.idxmax()) <= 3:
                upper_gap = lower_gap + 1
            if upper_gap <= lower_gap:
                label_y = nearby.max()
                offset = 12
                alignment = "bottom"
            else:
                label_y = nearby.min()
                offset = -12
                alignment = "top"

            # Highlight yearly data point
            ax.scatter(
                date,
                value,
                color=color,
                s=55,
                zorder=5,
                edgecolor="white",
                linewidth=1.2
            )

            # Percentage label without background
            ax.annotate(
                format_value(value),
                (date, label_y),
                textcoords="offset points",
                xytext=(0, offset),
                ha="center",
                va=alignment,
                fontsize=9,
                fontweight="bold",
                color="#173642",
                zorder=6,
                annotation_clip=False
            )

        # Highlight the most recent peak
        if not values.empty:
            peak_idx = values[values == values.max()].index[-1]
            peak_date = dates.loc[peak_idx]
            peak_value = values.loc[peak_idx]

            # Vertical dotted reference line
            ax.vlines(
                x=peak_date,
                ymin=lower,
                ymax=peak_value,
                colors="#F26B4F",
                linestyles=(0, (3, 4)),
                linewidth=1.3,
                alpha=0.75,
                zorder=2
            )

            # Peak marker
            ax.scatter(
                peak_date,
                peak_value,
                color="#F26B4F",
                s=85,
                edgecolor="white",
                linewidth=1.5,
                zorder=8
            )

            # Peak percentage
            ax.annotate(
                format_value(peak_value),
                xy=(peak_date, peak_value),
                xytext=(0, 24),
                textcoords="offset points",
                ha="center",
                va="bottom",
                fontsize=13,
                fontweight="bold",
                color="#E85D43",
                zorder=9
            )

            # Peak date
            ax.annotate(
                peak_date.strftime("%b %Y"),
                xy=(peak_date, peak_value),
                xytext=(0, 10),
                textcoords="offset points",
                ha="center",
                va="bottom",
                fontsize=9,
                color="#64748B",
                zorder=9
            )

        # Chart title
        ax.set_title(
            title,
            fontsize=20,
            fontweight="bold",
            color="#173642",
            pad=20
        )

        # Axis labels
        ax.set_xlabel("Year", fontsize=12)
        ax.set_ylabel(ylabel, fontsize=12)

        # Display years only
        ax.set_xticks(
            pd.date_range(
                start=dates.min(),
                end=dates.max(),
                freq="YS"
            )
        )

        ax.xaxis.set_major_formatter(
            mdates.DateFormatter("%Y")
        )

        # Axis limits
        ax.set_xlim(
            dates.min() - pd.Timedelta(days=120),
            dates.max() + pd.Timedelta(days=150)
        )

        ax.set_ylim(
            lower,
            values.max() + upper_pad
        )

        # Chart styling
        ax.set_axisbelow(True)

        ax.grid(
            axis="y",
            color="#E5EAF2",
            linewidth=0.8
        )

        ax.spines["top"].set_visible(False)
        ax.spines["right"].set_visible(False)

        ax.spines["left"].set_color("#CBD5E1")
        ax.spines["bottom"].set_color("#CBD5E1")

        ax.tick_params(
            axis="both",
            colors="#475569",
            labelsize=10
        )

        # Data source
        fig.text(
            0.08, 0.02,
            "Source: OpenDOSM, Department of Statistics Malaysia",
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


    # Chart 1: Unemployment Rate
    create_chart(
        "u_rate",
        "Malaysia Unemployment Rate",
        "Unemployment Rate (%)",
        "#2594B0",
        "unemployment_rate.png"
    )

    # Chart 2: Labour Force Participation Rate
    create_chart(
        "p_rate",
        "Malaysia Labour Force Participation Rate",
        "Participation Rate (%)",
        "#7955D9",
        "participation_rate.png"
    )

    create_chart("lf_employed", "Malaysia Employed Persons",
                 "Employed persons (millions)", "#246BFD", "employed_persons.png")
    create_chart("lf_unemployed", "Malaysia Unemployed Persons",
                 "Unemployed persons (thousands)", "#FA705F", "unemployed_persons.png")

else:
    print("Failed to retrieve data.")
    print(response.text)
