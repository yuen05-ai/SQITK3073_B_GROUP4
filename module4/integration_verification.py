"""Appendix B.6.2. Run from module4. Reads the project database only."""
import sqlite3
from pathlib import Path
from contextlib import closing
import pandas as pd

db = Path(__file__).resolve().parents[1] / "hr_project.db"
with closing(sqlite3.connect(db.as_uri() + "?mode=ro", uri=True)) as conn:
    def read(table):
        return pd.read_sql_query("SELECT * FROM " + table, conn)

    labour = read("labour_market")
    economy = read("economic_indicators")
    staff = read("employee")
    salary = read("salary_benchmark")

# Count years with 12 distinct months and complete indicators.
dates = pd.to_datetime(labour["date"])
labour["month"] = dates.dt.month
annual = labour.groupby(dates.dt.year).agg(
    rows=("month", "size"), months=("month", "nunique"),
    unemployment=("u_rate", "count"), participation=("p_rate", "count"))
complete = annual.index[annual.eq(12).all(axis=1)]
valid = economy.dropna(subset=["gdp_growth", "inflation_rate"])
years = sorted(complete.intersection(valid["year"]))
period = f"{len(years)}"
if years:
    period += (f" ({years[0]}-{years[-1]})" if years[-1]-years[0]+1 == len(years)
               else " " + str(years))

# Confirm the saved validation flags against the salary ranges and staff records.
roles = staff[["Department", "JobRole"]].drop_duplicates()
joined = salary.merge(roles, how="left", left_on=["department", "internal_role"],
                      right_on=["Department", "JobRole"], validate="many_to_one")
matched = joined.mapping_status.eq("title_match") & joined.JobRole.notna()
passed = (joined.pay_status.eq("range_ok") & (joined.low > 0)
          & (joined.low < joined.average) & (joined.average < joined.high))
eligible = staff.dropna(subset=["Department", "JobRole", "Salary", "AttritionFlag"])
n = len(salary)
print("APPENDIX B.6.2 | DATA INTEGRATION VERIFICATION")
print("-" * 54)
results = {
    "OpenDOSM monthly records": len(labour),
    "World Bank annual records": len(economy),
    "Complete overlapping years": period,
    "Salary benchmark records": n,
    "Duplicate salary job roles": salary.role.duplicated().sum(),
    "Salary range checks passed": f"{passed.sum()}/{n}",
    "Confirmed internal job title matches": f"{matched.sum()}/{n}",
    "Roles passing both checks": f"{(passed & matched).sum()}/{n}",
    "Employees included in median analysis": len(eligible),
    "Total recorded departures": eligible.AttritionFlag.sum()
}
for label, value in results.items():
    print(f"{label:<39} {value}")
print("-" * 54)
print("Salary review:", ", ".join(joined.loc[~passed, "role"]) or "None")
print("Unmatched roles:", ", ".join(joined.loc[~matched, "role"]) or "None")
