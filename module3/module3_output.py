"""Module 3 results in the same format as the report (5.3.1 to 5.3.5).
Run from the project folder:  python analysis/module3_output.py
Optional budget:               python analysis/module3_output.py 5000
"""
import importlib
import sys
from pathlib import Path

import dash
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))  # project root
dash.register_page = lambda *args, **kwargs: None  # import the page without starting the dashboard
m = importlib.import_module("pages.module3")

budget = int(sys.argv[1]) if len(sys.argv) > 1 else 5000
rows = m.OPTIONS
plan = sorted(m.optimise(rows, budget), key=lambda r: -r[2])
alt = m.highest_risk_first(rows, budget)

print("5.3.1 Selected employees")
print(f"Number of employees selected: {len(plan)}")
for r in plan:
    print(r[0])

print("\n5.3.2 Recommended retention actions")
print(pd.DataFrame({"EmployeeID": [r[0] for r in plan], "Action": [r[1] for r in plan]}).to_string(index=False))

print("\n5.3.3 Total budget used")
print(f"Available budget: RM{budget:,.2f}")
print(f"Total budget used: RM{m.cost(plan):,.2f}")

print("\n5.3.4 Estimated retention benefit")
print(f"Estimated departures avoided: {m.benefit(plan):.3f}")

print("\n5.3.5 Comparison against alternative strategies")
print(pd.DataFrame({
    "Strategy": ["Integer programming", "Highest risk first"],
    "EmployeesSelected": [len(plan), len(alt)],
    "BudgetUsed_RM": [m.cost(plan), m.cost(alt)],
    "EstimatedBenefit": [round(m.benefit(plan), 3), round(m.benefit(alt), 3)],
}).to_string(index=False))