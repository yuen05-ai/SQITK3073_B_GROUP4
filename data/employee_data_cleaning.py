"""Run this file from the project's data folder. Existing data must match."""
from pathlib import Path
import sqlite3
from contextlib import closing
import pandas as pd

folder = Path(__file__).resolve().parent
db_path = folder.parent / "hr_project.db"
output = folder / "employee_clean.csv"

# 1. Read the original records and keep EmployeeID as the identifier.
df = pd.read_csv(folder / "Employee.csv", encoding="utf-8-sig")
print("Original rows and columns:", df.shape)
df = df.drop(columns=["FirstName", "LastName"])
df = df.rename(columns={"DistanceFromHome (KM)": "DistanceFromHomeKM"})

# 2. Remove extra spaces. This also combines the two Marketing labels.
for col in ["BusinessTravel", "Ethnicity", "EducationField"]:
    cleaned = df[col].str.strip()
    print(col, "values trimmed:", (df[col] != cleaned).sum())
    df[col] = cleaned.replace("", pd.NA)

df["HireDate"] = pd.to_datetime(df["HireDate"], format="%Y-%m-%d").dt.strftime("%Y-%m-%d")

# 3. Prepare the indicators and salary quartiles.
for col in ["Attrition", "OverTime"]:
    df[col + "Flag"] = df[col].map({"Yes": 1, "No": 0})

df["Salary"] = pd.to_numeric(df["Salary"])
df["SalaryGroup"] = pd.qcut(
    df["Salary"], 4, labels=["Q1 Lowest", "Q2", "Q3", "Q4 Highest"]
).astype(str)

# 4. Validate the cleaned dataset.
print("Cleaned rows and columns:", df.shape)
print("Missing values:", df.isna().sum().sum())
print("Duplicate employee IDs:", df["EmployeeID"].duplicated().sum())
if df.empty or df.isna().any().any() or not df["EmployeeID"].is_unique:
    raise ValueError("Check missing values, invalid flags or duplicate IDs.")

def verify(existing):
    # Preserve row order because the prediction model uses a fixed train/test split.
    pd.testing.assert_frame_equal(df, existing, check_dtype=False, check_exact=True)

if output.exists():
    verify(pd.read_csv(output))

# 5. Create the employee table if missing. Never replace existing project data.
with closing(sqlite3.connect(db_path)) as conn:
    exists = conn.execute(
        "SELECT 1 FROM sqlite_master WHERE type='table' AND name='employee'"
    ).fetchone()
    if not exists:
        df.to_sql("employee", conn, if_exists="fail", index=False)
    verify(pd.read_sql_query("SELECT * FROM employee ORDER BY rowid", conn))
    print("SQLite verification passed. All employee records match.")
    print(pd.read_sql_query("""
        SELECT OverTime, COUNT(*) AS Employees, SUM(AttritionFlag) AS Departures,
               ROUND(100.0 * AVG(AttritionFlag), 2) AS AttritionPercent
        FROM employee GROUP BY OverTime
    """, conn).to_string(index=False))

if not output.exists():
    df.to_csv(output, index=False, encoding="utf-8-sig")
print("Verified CSV:", output.name)
print("Total departures:", df["AttritionFlag"].sum())
