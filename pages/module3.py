"""Module 3: Retention budget optimisation (table-based layout, employees from the 20% test set)."""

from collections import namedtuple
from pathlib import Path
from urllib.parse import quote
import sqlite3

import dash
import numpy as np
import pandas as pd
from dash import Input, Output, dcc, html
from sklearn.compose import ColumnTransformer
from sklearn.linear_model import LogisticRegression
from sklearn.model_selection import train_test_split
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import OneHotEncoder, StandardScaler

dash.register_page(__name__, path="/module-3", name="Retention Budget Optimisation")

DB = Path(__file__).resolve().parent.parent / "hr_project.db"

# Project assumptions: (cost in RM, relative reduction in attrition probability)
ACTIONS = {"Overtime support": (800, 0.20), "Career coaching": (500, 0.10)}

Option = namedtuple("Option", ["id", "action", "prob", "cost", "benefit", "dept", "overtime"])


# ---------- Attrition probability: scikit-learn logistic regression pipeline ----------

def load_probabilities():
    conn = sqlite3.connect(DB.as_uri() + "?mode=ro", uri=True)
    try:
        df = pd.read_sql_query("SELECT * FROM employee", conn)
    finally:
        conn.close()

    features = ["Department", "BusinessTravel", "Salary", "YearsAtCompany", "OverTimeFlag"]
    X, y = df[features], df["AttritionFlag"]

    # 80/20 stratified train-test split (same as Module 2)
    X_train, X_test, y_train, _ = train_test_split(
        X, y, test_size=0.2, stratify=y, random_state=42)

    model = Pipeline([
        ("prep", ColumnTransformer([
            ("category", OneHotEncoder(drop="first"), ["Department", "BusinessTravel"]),
            ("scale", StandardScaler(), ["Salary", "YearsAtCompany"]),
            ("flag", "passthrough", ["OverTimeFlag"]),
        ])),
        ("clf", LogisticRegression(max_iter=1000)),
    ])
    model.fit(X_train, y_train)

    test_df = df.loc[X_test.index].copy()
    test_df["Probability"] = model.predict_proba(X_test)[:, 1]
    return test_df


def build_options():
    df = load_probabilities()
    rows = []
    for r in df[df.AttritionFlag == 0].itertuples():  # employees who have not left
        for action, (action_cost, effect) in ACTIONS.items():
            if action == "Overtime support" and r.OverTimeFlag != 1:
                continue
            rows.append(Option(
                id=r.EmployeeID, action=action, prob=r.Probability, cost=action_cost,
                benefit=r.Probability * effect, dept=r.Department,
                overtime="Yes" if r.OverTimeFlag == 1 else "No"))
    return rows


OPTIONS = build_options()


# ---------- Optimisation ----------

def optimise(rows, budget):
    """Exact integer programme: at most one action per employee, total cost <= budget.
    Solved by dynamic programming (all costs are multiples of RM100)."""
    unit = 100
    cap = int(budget // unit)
    people = {}
    for r in rows:
        people.setdefault(r.id, []).append(r)

    best = np.zeros(cap + 1)
    choice = []
    for options in people.values():
        new, pick = best.copy(), np.full(cap + 1, -1, dtype=np.int8)
        for i, r in enumerate(options):
            w = r.cost // unit
            if w <= cap:
                cand = np.full(cap + 1, -np.inf)
                cand[w:] = best[:cap + 1 - w] + r.benefit
                better = cand > new + 1e-12
                new[better], pick[better] = cand[better], i
        best = new
        choice.append(pick)

    plan, b = [], cap
    for options, pick in zip(reversed(list(people.values())), reversed(choice)):
        if pick[b] >= 0:
            plan.append(options[pick[b]])
            b -= options[pick[b]].cost // unit
    return plan


def highest_risk_first(rows, budget):
    chosen, done = [], set()
    for r in sorted(rows, key=lambda r: (-r.prob, -r.benefit)):
        if r.id not in done and r.cost <= budget:
            chosen.append(r)
            done.add(r.id)
            budget -= r.cost
    return chosen


def cost(plan):
    return sum(r.cost for r in plan)


def benefit(plan):
    return sum(r.benefit for r in plan)


# ---------- Page (table-based layout, same theme as Module 1) ----------

C_EMP = "Selected employees"
C_ACT = "Recommended retention actions"
C_BUD = "Total budget used"
C_BEN = "Estimated retention benefit"
C_CMP = "Comparison against alternative strategies"

CHOICES = [C_EMP, C_ACT, C_BUD, C_BEN, C_CMP]
LABELS = ["Selected employees", "Recommended actions", "Budget used", "Estimated benefit",
          "Strategy comparison"]
BENCHMARK_BUDGETS = [1000, 3000, 5000, 10000, 15000, 20000, 25000, 30000]

PAGE_STYLE = """
.m3-report{width:min(1320px,92%);margin:14px auto;color:var(--ink)}
.m3-report h1{font-size:30px;margin:0 0 10px;letter-spacing:-.8px}
.m3-report #m3-choice{width:100%;display:flex;gap:10px;flex-wrap:wrap;margin-bottom:10px}
.m3-report #m3-choice label{position:relative;cursor:pointer;padding:10px 20px;border-radius:28px;background:var(--card);border:1px solid var(--border);font:600 14px "Segoe UI",sans-serif;color:var(--muted)}
.m3-report #m3-choice input{position:absolute;opacity:0;width:1px}
.m3-report #m3-choice label:has(:checked){background:#246bfd;color:white!important;border-color:#246bfd;box-shadow:0 3px 10px #246bfd33}
.m3-report label:focus-within{outline:2px solid var(--teal)}
.m3-budget{background:var(--card);border:1px solid var(--border);border-radius:18px;box-shadow:var(--shadow);padding:10px 24px 6px;margin-bottom:12px}
.m3-budget h2{font-size:16px;margin:0 0 6px}
.m3-budget .rc-slider-mark-text,.m3-budget .dash-slider-mark{color:var(--muted)}
.m3-grid{display:grid;grid-template-columns:7fr 3fr;gap:16px;min-height:430px;height:calc(100dvh - 285px)}
.m3-grid section{min-width:0;background:var(--card);border:1px solid var(--border);border-radius:18px;box-shadow:var(--shadow);padding:18px}
.m3-grid .m3-plot{display:grid;grid-template-rows:minmax(0,1fr) auto;min-height:0;padding:16px 20px 12px;gap:10px}
.m3-table-wrap{overflow:auto;min-height:0;padding-right:4px}
.m3-table-title{font-size:18px;font-weight:700;margin:0 0 12px;color:var(--ink)}
.m3-table-subtitle{font-size:14px;font-weight:600;margin:18px 0 8px;color:var(--muted)}
.m3-table{width:100%;border-collapse:collapse;font-size:13.5px}
.m3-table thead th{position:sticky;top:0;background:var(--card);text-align:left;padding:10px 12px;border-bottom:2px solid var(--border);color:var(--muted);font-weight:600;white-space:nowrap}
.m3-table tbody td{padding:9px 12px;border-bottom:1px solid var(--border);color:var(--ink)}
.m3-table tbody tr:hover{background:rgba(36,107,253,0.06)}
.m3-table tbody tr.m3-total-row td{font-weight:700;border-top:2px solid var(--border);border-bottom:none}
.m3-table tbody tr.m3-highlight-row td{background:rgba(36,107,253,0.10);font-weight:600}
.m3-num{text-align:right;font-variant-numeric:tabular-nums}
.m3-grid small{color:var(--muted);font-size:12px}
.m3-grid aside{display:grid;grid-template-rows:1fr auto;gap:14px;font-size:14px}
.m3-grid h2{font-size:19px;margin:0 0 10px}
.m3-grid strong{display:block;font-size:35px;color:var(--blue);margin-bottom:4px}
.m3-grid ul{border-top:1px solid var(--border);padding:10px 0 0 18px;font-size:13px;line-height:2}
.m3-grid li::marker{color:var(--blue)}
.m3-tip{background:var(--teal-tint);border-left:4px solid var(--teal);border-radius:18px;padding:13px 18px;line-height:1.55;font-size:13px}
.m3-tip h3{color:var(--teal);margin:0 0 6px;font-size:17px}
@media(max-width:900px){.m3-grid{grid-template-columns:1fr;height:auto}.m3-plot{height:440px}.m3-report #m3-choice label{padding:8px 12px}}
"""

layout = html.Main([
    html.Link(rel="stylesheet", href="data:text/css;charset=utf-8," + quote(PAGE_STYLE)),
    html.H1("Retention Budget Optimisation"),
    dcc.RadioItems(id="m3-choice", options=[dict(label=k, value=v) for k, v in zip(LABELS, CHOICES)],
                   value=C_EMP),
    html.Div([
        html.H2("Retention budget (RM)"),
        dcc.Slider(id="m3-budget", min=1000, max=30000, step=500, value=5000,
                   marks={v: f"{v:,}" for v in [1000, 5000, 10000, 20000, 30000]}),
    ], className="m3-budget"),
    html.Div([
        html.Section([
            html.Div(id="m3-table-display", className="m3-table-wrap"),
            html.Small("Source: Project employee dataset (20% test set). Costs and effects are assumptions."),
        ], className="m3-plot"),
        html.Aside([
            html.Section([
                html.H2("💡 Key Insights"),
                html.Strong(id="m3-rate"),
                html.Div(id="m3-caption", style={"color": "var(--muted)"}),
                html.Ul(id="m3-points"),
            ]),
            html.Div([html.H3("🎯 HR Recommendation"), html.Div(id="m3-advice")], className="m3-tip"),
        ]),
    ], className="m3-grid"),
], className="m3-report")


def make_table(headers, rows, num_cols=None, total_last=False, highlight_rows=None):
    num_cols, highlight_rows = set(num_cols or []), set(highlight_rows or [])
    thead = html.Thead(html.Tr([html.Th(h, className="m3-num" if i in num_cols else "")
                                for i, h in enumerate(headers)]))
    body_rows = []
    for idx, row in enumerate(rows):
        cls = ""
        if total_last and idx == len(rows) - 1:
            cls = "m3-total-row"
        elif idx in highlight_rows:
            cls = "m3-highlight-row"
        body_rows.append(html.Tr([html.Td(cell, className="m3-num" if i in num_cols else "")
                                  for i, cell in enumerate(row)], className=cls))
    return html.Table([thead, html.Tbody(body_rows)], className="m3-table")


def show_table(choice, plan, budget):
    if choice == C_EMP:
        rows = [[r.id, r.dept, r.overtime, f"{r.prob:.2%}", r.action, f"RM{r.cost:,}"] for r in plan]
        return html.Div([
            html.Div(f"Selected employees ({len(plan)} employees)", className="m3-table-title"),
            make_table(["Employee ID", "Department", "Overtime", "Attrition Risk",
                        "Recommended Action", "Cost (RM)"], rows, num_cols={3, 5}),
        ])

    if choice == C_ACT:
        rows, total_emp, total_cost = [], 0, 0
        for action, (unit_cost, effect) in ACTIONS.items():
            cnt = sum(1 for r in plan if r.action == action)
            total_emp += cnt
            total_cost += cnt * unit_cost
            rows.append([action, f"RM{unit_cost:,}", f"{effect:.0%}", f"{cnt}", f"RM{cnt * unit_cost:,}"])
        rows.append(["Total", "-", "-", f"{total_emp}", f"RM{total_cost:,}"])
        return html.Div([
            html.Div("Recommended retention actions", className="m3-table-title"),
            make_table(["Action", "Cost Each (RM)", "Relative Reduction", "Employees Selected",
                        "Total Cost (RM)"], rows, num_cols={1, 2, 3, 4}, total_last=True),
        ])

    if choice == C_BUD:
        used = cost(plan)
        rows = [[a, f"RM{sum(r.cost for r in plan if r.action == a):,}",
                 f"{sum(r.cost for r in plan if r.action == a) / budget:.1%}"] for a in ACTIONS]
        rows.append(["Unused budget", f"RM{budget - used:,}", f"{(budget - used) / budget:.1%}"])
        rows.append(["Total budget", f"RM{budget:,}", "100.0%"])
        return html.Div([
            html.Div("Total budget used", className="m3-table-title"),
            make_table(["Budget Category", "Amount (RM)", "Share of Budget"], rows,
                       num_cols={1, 2}, total_last=True),
        ])

    if choice == C_BEN:
        rows = [[r.id, r.action, f"{r.prob:.2%}", f"{(r.prob - r.benefit):.2%}", f"{r.benefit:.3f}"]
                for r in plan]
        before, avoided = sum(r.prob for r in plan), benefit(plan)
        rows.append(["Total", f"{len(plan)} actions", f"{before:.3f}", f"{before - avoided:.3f}",
                     f"{avoided:.3f}"])
        return html.Div([
            html.Div("Estimated retention benefit", className="m3-table-title"),
            make_table(["Employee ID", "Action", "Risk Without Action", "Risk After Action",
                        "Expected Reduction"], rows, num_cols={2, 3, 4}, total_last=True),
        ])

    hr_plan = highest_risk_first(OPTIONS, budget)
    current = [
        ["Integer programming", f"{len(plan)}", f"RM{cost(plan):,}", f"{benefit(plan):.3f}"],
        ["Highest risk first", f"{len(hr_plan)}", f"RM{cost(hr_plan):,}", f"{benefit(hr_plan):.3f}"],
    ]
    bench_rows, highlight = [], set()
    for i, b in enumerate(sorted(set(BENCHMARK_BUDGETS + [budget]))):
        ip_val, hr_val = benefit(optimise(OPTIONS, b)), benefit(highest_risk_first(OPTIONS, b))
        if b == budget:
            highlight.add(i)
        bench_rows.append([f"RM{b:,}" + (" (Current)" if b == budget else ""),
                           f"{ip_val:.3f}", f"{hr_val:.3f}", f"{ip_val - hr_val:+.3f}"])
    return html.Div([
        html.Div(f"Strategy comparison at RM{budget:,}", className="m3-table-title"),
        make_table(["Strategy", "Employees Selected", "Budget Used", "Expected Departures Avoided"],
                   current, num_cols={1, 2, 3}, highlight_rows={0}),
        html.Div("Comparison across budget levels (expected departures avoided)",
                 className="m3-table-subtitle"),
        make_table(["Budget (RM)", "Integer Programming", "Highest Risk First", "Difference"],
                   bench_rows, num_cols={1, 2, 3}, highlight_rows=highlight),
    ])


def insights(choice, plan, budget):
    used, avoided = cost(plan), benefit(plan)
    people = {r.id: r.prob for r in OPTIONS}
    mean_all = sum(people.values()) / len(people)
    probs = [r.prob for r in plan]
    by_action = {a: [r for r in plan if r.action == a] for a in ACTIONS}

    if choice == C_EMP:
        overtime = sum(1 for r in plan if r.overtime == "Yes")
        return (f"{len(plan)}", "Employees selected",
                [f"Average predicted probability: {sum(probs) / len(probs):.1%}.",
                 f"Range: {min(probs):.1%} to {max(probs):.1%}.",
                 f"{overtime} of {len(plan)} work overtime.",
                 f"Average for all {len(people):,} current test employees: {mean_all:.1%}."],
                "These employees have the highest estimated risk for the cost of helping them. "
                "Discuss support with their managers first; the list is a suggestion for HR review.")
    if choice == C_ACT:
        return (f"{len(plan)}", "Actions recommended",
                [f"{a}: {len(rows)} employees (RM{ACTIONS[a][0]:,} each)." for a, rows in by_action.items()],
                "Overtime support only suits employees who work overtime, while career coaching is open "
                "to everyone. Confirm each person's situation before offering either.")
    if choice == C_BUD:
        return (f"RM{used:,}", f"of RM{budget:,} used ({used / budget:.0%})",
                [f"{a}: RM{sum(r.cost for r in rows):,}." for a, rows in by_action.items()]
                + [f"Unused: RM{budget - used:,}.",
                   "The cheapest action costs RM500, so a smaller leftover cannot fund another one."],
                "If only a little money is left, a small increase in the budget may fund one more action.")
    if choice == C_BEN:
        before = sum(probs)
        return (f"{avoided:.3f}", "Expected departures avoided",
                [f"Without action: {before:.2f} expected departures among these employees.",
                 f"After action: {before - avoided:.2f}.",
                 f"About {avoided / used * 1000:.3f} avoided per RM1,000."],
                "These are expected values from the assumed effects (20% and 10%), not counts of real "
                "employees. Replace the assumptions with real company figures when available.")
    hr = benefit(highest_risk_first(OPTIONS, budget))
    return (f"{avoided:.3f}", "Integer programming benefit",
            [f"Highest risk first: {hr:.3f}.", f"Difference: {avoided - hr:+.3f}.",
             "Both strategies give the same result at this budget." if abs(avoided - hr) < 1e-9
             else "Integer programming does better at this budget."],
            "Ranking by risk can already be optimal under the current assumptions. Optimisation matters "
            "more when costs, effects or eligibility rules change.")


@dash.callback(
    Output("m3-table-display", "children"), Output("m3-rate", "children"),
    Output("m3-caption", "children"), Output("m3-points", "children"), Output("m3-advice", "children"),
    Input("m3-choice", "value"), Input("m3-budget", "value"),
)
def update_module(choice, budget):
    plan = sorted(optimise(OPTIONS, budget), key=lambda r: -r.prob)
    rate, caption, points, advice = insights(choice, plan, budget)
    return show_table(choice, plan, budget), rate, caption, [html.Li(p) for p in points], advice