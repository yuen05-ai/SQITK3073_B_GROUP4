"""HR executive overview — Dash page, using the shared read-only database."""
from contextlib import closing
from pathlib import Path
import sqlite3

import dash
from dash import dcc, html
import pandas as pd


dash.register_page(__name__, path="/", name="Overview")
DB_PATH = Path(__file__).resolve().parent.parent / "hr_project.db"
BLUE, TEAL, CORAL, PURPLE = "var(--blue)", "var(--teal)", "var(--coral)", "var(--purple)"
INK, MUTED = "var(--ink)", "var(--muted)"


def get_summary():
    with closing(sqlite3.connect(DB_PATH.as_uri() + "?mode=ro", uri=True)) as conn:
        df = pd.read_sql_query("SELECT AttritionFlag, OverTimeFlag FROM employee", conn)
    if not df["AttritionFlag"].isin([0, 1]).all() or not df["OverTimeFlag"].isin([0, 1]).all():
        raise ValueError("Invalid employee flags in shared database")
    total = len(df)
    left = int(df["AttritionFlag"].sum())
    overtime = df.groupby("OverTimeFlag")["AttritionFlag"].mean() * 100
    return total, left, total - left, overtime.get(1), overtime.get(0)


def grid(children, minimum=220):
    return html.Div(children, style={"display": "grid", "gridTemplateColumns":
        f"repeat(auto-fit, minmax(min(100%, {minimum}px), 1fr))", "gap": "14px"})


def page_link(path, text, color=BLUE, button=False):
    page = next((p for p in dash.page_registry.values() if p["path"] == path), None)
    style = {"color": color, "fontWeight": 650, "fontSize": "14px", "textDecoration": "none"}
    if page is None:
        return html.Span("Coming soon", style={"color": MUTED, "fontSize": "13px"})
    if button:
        style.update({"background": "#FFFFFF", "color": "#193C79", "padding": "10px 16px",
                      "borderRadius": "9px", "display": "inline-block"})
    return dcc.Link(text + " →", href=page["relative_path"], style=style)


def metric(label, value, note, color):
    return html.Div([
        html.Div(label, style={"fontSize": "14px", "fontWeight": 650, "color": MUTED}),
        html.Strong(value, className="metric-value", style={"fontSize": "clamp(30px, 3vw, 40px)",
                    "color": color, "margin": "8px 0 4px"}),
        html.Div(note, style={"fontSize": "12px", "color": MUTED}),
    ], className="metric-card", style={"textAlign": "left", "padding": "15px 18px",
                                      "borderTopColor": color, "borderTopWidth": "3px"})


def module_card(number, category, title, description, path, color, tint):
    return html.Section([
        html.Div([
            html.Span(number, style={"background": tint, "color": color, "borderRadius": "8px",
                                     "padding": "7px 10px", "fontWeight": 700}),
            html.Span(category, style={"color": MUTED, "fontSize": "11px", "fontWeight": 650,
                                        "letterSpacing": ".35px"}),
        ], style={"display": "flex", "alignItems": "center", "gap": "9px"}),
        html.H3(title, style={"fontSize": "17px", "lineHeight": "1.3", "margin": "12px 0 6px"}),
        html.P(description, style={"fontSize": "13px", "color": MUTED, "lineHeight": "1.5",
                                    "margin": "0 0 14px", "flex": 1}),
        html.Div(page_link(path, "Explore module", color), style={"marginTop": "auto"}),
    ], className="chart-card", style={"display": "flex", "flexDirection": "column",
                                       "padding": "17px", "minWidth": 0})


def layout():
    total, left, stayed, ot, no_ot = get_summary()
    rate = 100 * left / total if total else 0
    stayed_rate = 100 * stayed / total if total else 0
    if pd.notna(ot) and pd.notna(no_ot):
        insight = [
            html.Div([html.Strong(f"{ot:.1f}%", style={"color": CORAL, "fontSize": "30px"}),
                      html.Span(" vs ", style={"color": MUTED}),
                      html.Strong(f"{no_ot:.1f}%", style={"color": TEAL, "fontSize": "30px"})]),
            html.P("Recorded attrition: overtime vs no overtime.", style={"margin": "5px 0", "fontSize": "13px", "color": MUTED}),
            html.P("Review overtime patterns before choosing retention actions.", style={"margin": "5px 0 9px", "fontSize": "13px", "color": INK}),
        ]
    else:
        insight = [html.P("Both overtime groups are required for comparison.", style={"color": MUTED})]
    return html.Main([
        html.Section([
            html.Div([
                html.Div("HR DECISION SUPPORT", style={"fontSize": "11px", "letterSpacing": "1.6px",
                         "fontWeight": 700, "color": "#C8DBFF", "marginBottom": "7px"}),
                html.H1("HR Analytics Overview", style={"textAlign": "left", "color": "white",
                        "fontSize": "clamp(25px, 3vw, 34px)", "lineHeight": "1.2"}),
                html.P("Understand employee attrition, estimate risk and plan retention actions.",
                       style={"color": "#E4EDFF", "fontSize": "14px", "margin": "8px 0 0"}),
            ], style={"flex": "1 1 300px", "minWidth": 0}),
            html.Div(page_link("/module-1", "View attrition analysis", button=True)),
        ], style={"background": "linear-gradient(115deg, #192B42, #244E91)", "borderRadius": "16px",
                  "padding": "22px 26px", "display": "flex", "alignItems": "center", "gap": "16px",
                  "flexWrap": "wrap", "justifyContent": "space-between", "marginBottom": "18px"}),
        grid([
            metric("Employee records", f"{total:,}", "Total dataset", BLUE),
            metric("Recorded departures", f"{left:,}", "Attrition = Yes", CORAL),
            metric("Did not leave", f"{stayed:,}", "Attrition = No", TEAL),
            metric("Attrition rate", f"{rate:.2f}%" if total else "N/A", "Departures / total records", CORAL),
        ], 205),
        html.Div([
            html.Section([
                html.H2("Workforce snapshot", style={"margin": "0 0 12px", "fontSize": "18px"}),
                html.Div([
                    html.Div(style={"width": f"{stayed_rate}%", "background": TEAL}),
                    html.Div(style={"width": f"{rate}%", "background": CORAL}),
                ], role="img", **{"aria-label": f"{stayed_rate:.2f}% did not leave; {rate:.2f}% recorded departures"},
                   style={"display": "flex", "height": "13px", "borderRadius": "8px", "overflow": "hidden", "background": "var(--track)"}),
                html.Div([
                    html.Span(f"● Did not leave: {stayed_rate:.2f}%", style={"color": TEAL}),
                    html.Span(f"● Departures: {rate:.2f}%", style={"color": CORAL}),
                ], style={"display": "flex", "justifyContent": "space-between", "flexWrap": "wrap", "gap": "8px",
                          "fontSize": "13px", "fontWeight": 600, "marginTop": "12px"}),
                html.P("Historical employee records, not a live headcount.", className="chart-source"),
            ], className="chart-card", style={"padding": "18px", "flex": "1.2 1 360px", "minWidth": 0}),
            html.Section([
                html.H2("Key HR insight", style={"margin": "0 0 6px", "fontSize": "18px"}),
                *insight, page_link("/module-1", "Explore attrition factors"),
            ], className="chart-card", style={"padding": "18px", "flex": "1 1 300px", "minWidth": 0}),
        ], style={"display": "flex", "flexWrap": "wrap", "gap": "14px", "margin": "18px 0 22px"}),
        html.H2("Explore the analytics", style={"fontSize": "22px", "margin": "0 0 4px"}),
        html.P("From historical patterns to retention planning.", style={"margin": "0 0 12px", "fontSize": "14px", "color": MUTED}),
        grid([
            module_card("01", "DESCRIPTIVE", "Employee Attrition Analysis", "Identify employee groups with higher recorded attrition.", "/module-1", BLUE, "var(--blue-tint)"),
            module_card("02", "PREDICTIVE", "Attrition Risk Prediction", "Explore individual risk estimates and risk categories.", "/module-2", PURPLE, "var(--purple-tint)"),
            module_card("03", "PRESCRIPTIVE", "Retention Budget Optimisation", "Compare retention actions under a limited budget.", "/module-3", TEAL, "var(--teal-tint)"),
            module_card("04", "EXTERNAL CONTEXT", "Malaysia Labour Market", "Review unemployment and participation trends from OpenDOSM.", "/labour-market", "var(--amber)", "var(--amber-tint)"),
        ], 230),
        html.P("Source: Project employee dataset · OpenDOSM is presented separately. For HR decision support; recommendations require human review.",
               className="chart-source", style={"marginTop": "17px", "fontSize": "12px"}),
    ], className="market-page", style={"padding": "22px 0 30px"})
