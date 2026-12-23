from __future__ import annotations

from importlib.util import module_from_spec, spec_from_file_location
from pathlib import Path
from typing import Any, cast

import dash
from dash import Input, Output, callback, dash_table, dcc, html
import plotly.express as px
import plotly.graph_objects as go


def _load_scorer():
    pages_dir = Path(__file__).resolve().parent
    root_dir = pages_dir.parent
    candidates = [
        root_dir / "module 2" / "model_module2.py",
        root_dir / "module2" / "model_module2.py",
        root_dir / "model_module2.py",
        pages_dir / "model_module2.py",
    ]
    found = next((p for p in candidates if p.is_file()), None)
    if found is None:
        matches = list(root_dir.rglob("model_module2.py"))
        found = matches[0] if matches else None

    if found is None:
        raise FileNotFoundError(
            f"model_module2.py not found under {root_dir}. "
            "Place it in 'module 2/model_module2.py'."
        )

    spec = spec_from_file_location("model_module2_runtime", found)
    if spec is None or spec.loader is None:
        raise ImportError(f"Cannot load module spec from {found}")

    module = module_from_spec(spec)
    spec.loader.exec_module(module)
    return module.load_and_score_module2


load_and_score_module2 = _load_scorer()

dash.register_page(__name__, path="/module-2", name="Attrition Risk Prediction")

METRICS, COEF_DF, SCORED_TEST, _ = load_and_score_module2()

# Neutral tokens that play nicely with global Dash/assets CSS
FONT_STACK = "'Inter', system-ui, -apple-system, 'Segoe UI', Roboto, sans-serif"
CANVAS_BG = "var(--bg, #F8FAFC)"
CARD_BG = "var(--card, #FFFFFF)"
BORDER = "var(--border, #E2E8F0)"
TEXT_PRIMARY = "var(--ink, #0F172A)"
TEXT_SECONDARY = "var(--nav, #475569)"
TEXT_MUTED = "var(--muted, #64748B)"
ACCENT = "var(--purple, #4F46E5)"
ACCENT_SOFT = "var(--purple-tint, #EEF2FF)"
BAR_NEUTRAL = "#CBD5E1"
BAR_MID = "#94A3B8"

GRAPH_CONFIG: dict[str, Any] = {
    "displayModeBar": False,
    "responsive": True,
}


def _columns(cols: list[str]) -> list[dict[str, Any]]:
    return [{"name": col.replace("_", " ").title(), "id": col} for col in cols]


def _graph(fig: go.Figure, height: int = 380) -> dcc.Graph:
    return dcc.Graph(
        figure=fig,
        config=GRAPH_CONFIG,
        style={"width": "100%", "height": f"{height}px", "minHeight": f"{height}px"},
    )


def _style_chart(
    fig: go.Figure,
    dark: bool,
    height: int = 380,
    top_margin: int = 72,
    left_margin: int = 56,
    bottom_margin: int = 56,
) -> go.Figure:
    CARD_BG = "#1E293B" if dark else "#FFFFFF"
    TEXT_PRIMARY = "#E2E8F0" if dark else "#0F172A"
    TEXT_SECONDARY = "#CBD5E1" if dark else "#475569"
    TEXT_MUTED = "#AAB9CE" if dark else "#64748B"
    BORDER = "#475569" if dark else "#E2E8F0"
    fig.update_layout(
        template="plotly_dark" if dark else "plotly_white",
        autosize=True,
        height=height,
        font={"family": FONT_STACK, "color": TEXT_PRIMARY, "size": 12},
        paper_bgcolor=CARD_BG,
        plot_bgcolor=CARD_BG,
        margin={"l": left_margin, "r": 24, "t": top_margin, "b": bottom_margin},
        title={
            "font": {"size": 14.5, "weight": 600, "color": TEXT_PRIMARY},
            "x": 0.0,
            "y": 0.96,
            "xanchor": "left",
            "yanchor": "top",
        },
        legend={
            "orientation": "h",
            "yanchor": "bottom",
            "y": 1.02,
            "xanchor": "left",
            "x": 0.0,
            "font": {"size": 11.5, "color": TEXT_SECONDARY},
            "bgcolor": "rgba(0,0,0,0)",
        },
    )
    fig.update_xaxes(
        automargin=True,
        showgrid=False,
        zeroline=False,
        showline=True,
        linecolor=BORDER,
        tickfont={"color": TEXT_MUTED, "size": 11.5},
        title_font={"color": TEXT_SECONDARY, "size": 12},
        title_standoff=10,
    )
    fig.update_yaxes(
        automargin=True,
        showgrid=False,
        zeroline=False,
        showline=True,
        linecolor=BORDER,
        tickfont={"color": TEXT_MUTED, "size": 11.5},
        title_font={"color": TEXT_SECONDARY, "size": 12},
        title_standoff=10,
    )
    return fig


def _kpi_item(label, value, note, color):
    return html.Div([
        html.Span(label), html.Strong(value), html.Small(note)
    ], className="m2-kpi", style={"--tone": f"var(--{color})"})


def _styled_table(records: list[dict[str, Any]], columns: list[str], page_size: int = 12) -> dash_table.DataTable:
    return dash_table.DataTable(
        data=records,
        columns=cast(Any, _columns(columns)),
        page_size=page_size,
        sort_action="native",
        fixed_rows={"headers": True},
        style_table={"overflowX": "auto", "width": "100%", "border": f"1px solid {BORDER}", "borderRadius": "10px"},
        style_header={
            "backgroundColor": CANVAS_BG,
            "color": TEXT_SECONDARY,
            "fontFamily": FONT_STACK,
            "fontSize": "11.5px",
            "fontWeight": "600",
            "textTransform": "uppercase",
            "border": "none",
            "borderBottom": f"1px solid {BORDER}",
            "padding": "10px 14px",
            "textAlign": "left",
        },
        style_cell={
            "backgroundColor": CARD_BG,
            "color": TEXT_PRIMARY,
            "fontFamily": FONT_STACK,
            "fontSize": "13px",
            "border": "none",
            "borderBottom": f"1px solid {CANVAS_BG}",
            "padding": "10px 14px",
            "textAlign": "left",
            "fontVariantNumeric": "tabular-nums",
        },
        style_data_conditional=[
            {
                "if": {"filter_query": "{risk_tier} = 'High'"},
                "backgroundColor": ACCENT_SOFT,
                "color": ACCENT,
                "fontWeight": "600",
            },
        ],
    )


high_risk_count = int((SCORED_TEST["risk_tier"] == "High").sum())

layout = html.Main([
    html.Div([
        html.H1("Attrition Risk Prediction"),
        html.Span(f"Logistic regression · 20% test set · {METRICS['n_test']} employees"),
    ], className="m2-heading"),
    dcc.RadioItems(
        id="m2-tabs", value="overview", className="m2-nav",
        options=[{"label": label, "value": key} for key, label in [
            ("overview", "Overview & ROC"), ("tiers", "Risk Tiers"),
            ("drivers", "Feature Drivers"), ("watchlist", "High-Risk Watchlist")
        ]]
    ),
    html.Div([
        _kpi_item("ROC-AUC", f"{METRICS['roc_auc']:.2%}", "Risk ranking", "purple"),
        _kpi_item("Accuracy", f"{METRICS['accuracy']:.2%}", "At a 50% cutoff", "teal"),
        _kpi_item("Recall", f"{METRICS['recall']:.2%}", "Leavers identified", "amber"),
        _kpi_item("High Risk", str(high_risk_count), "Test scores ≥ 60%", "coral"),
        _kpi_item("Active Test Staff", f"{METRICS['n_active_test']} / {METRICS['n_test']}", "Eligible for support", "blue")
    ], className="m2-kpis"),
    html.Div([
        html.Section(id="m2-main-card", className="m2-panel"),
        html.Aside(id="m2-summary")
    ], className="m2-workspace")
], className="m2-shell")


@callback(Output("m2-summary", "children"), Input("m2-tabs", "value"))
def summary(tab):
    active = SCORED_TEST[SCORED_TEST["AttritionFlag"] == 0]
    active_high = int((active["risk_tier"] == "High").sum())
    if tab == "tiers":
        tone = "coral"
        lines = [f"{tier} risk ({band}): {int((SCORED_TEST['risk_tier'] == tier).sum())} employees."
                 for tier, band in [("Low", "below 30%"), ("Medium", "30% to under 60%"), ("High", "60% or more")]]
        advice = f"Of the {high_risk_count} high-risk cases, {active_high} are still employed. Review their support needs before assigning a budget."
    elif tab == "drivers":
        tone = "teal"
        lines = []
        for key, label in [("max", "Highest coefficient"), ("min", "Lowest coefficient")]:
            row = COEF_DF.sort_values("log_odds").iloc[-1 if key == "max" else 0]
            lines.append(f"{label}: {str(row['feature']).replace('_', ' ')} ({row['log_odds']:+.2f}).")
        lines.append("Positive values raise the predicted risk. The size of each effect depends on the unit used.")
        advice = "Use these patterns to guide staff discussions. A coefficient alone cannot explain why someone left."
    elif tab == "watchlist":
        tone = "blue"
        top = active.nlargest(15, "predicted_prob")
        lines = [f"The list shows the {len(top)} highest scores among {len(active)} active test employees.",
                 f"{int((top['risk_tier']=='High').sum())} meet the 60% high-risk threshold.",
                 f"{int((top['OverTimeFlag']==1).sum())} have recorded overtime."]
        advice = "Offer confidential check-ins. Ask employees about workload and career goals before choosing support."
    else:
        tone = "purple"
        tn, fp, fn, tp = [int(v) for row in METRICS["confusion_matrix"] for v in row]
        lines = [f"At the 50% cutoff, the model identified {tp} of {tp+fn} recorded leavers and missed {fn}.",
                 f"Precision was {METRICS['precision']:.2%}. The F1-score was {METRICS['f1']:.2%}.",
                 "The watchlist uses a separate 60% cutoff for the high-risk tier."]
        advice = "Include employees outside the watchlist in regular check-ins. The model misses some employees who may need support."
    return [
        html.Section([html.H2("Key Insights"), html.Ul([html.Li(x) for x in lines])], className="m2-panel"),
        html.Section([html.H2("HR Recommendation"), html.P(advice)], className="m2-panel m2-advice",
                     style={"--tone": f"var(--{tone})"})
    ]


@callback(Output("m2-main-card", "children"), Input("m2-tabs", "value"), Input("app-theme", "data"))
def render_m2_tab(tab: str, theme: str) -> list[Any]:
    dark = theme == "dark"
    accent = "#B4A5FF" if dark else "#4F46E5"
    neutral = "#64748B" if dark else BAR_NEUTRAL
    if tab == "tiers":
        tier_counts = (
            SCORED_TEST["risk_tier"]
            .value_counts()
            .reindex(["Low", "Medium", "High"], fill_value=0)
            .reset_index()
        )
        tier_counts.columns = ["Risk Tier", "Employees"]
        max_val = max(int(tier_counts["Employees"].max()), 1)

        labels = tier_counts["Risk Tier"].tolist()
        counts = tier_counts["Employees"].tolist()
        fig = go.Figure()
        gradients = {
            "Low": ("#BEE3E6", "#2594B0"),
            "Medium": ("#D7CBF9", "#7955D9"),
            "High": ("#FAA08F", "#FA705F"),
        }
        for i, n in enumerate(counts):
            light, deep = gradients[labels[i]]
            if n:
                fig.add_scatter(
                    x=[i-.32, i+.32, i+.32, i-.32, i-.32],
                    y=[0, 0, n, n, 0], mode="lines", line_width=0,
                    fill="toself", hoverinfo="skip",
                    fillgradient=dict(type="vertical", start=0, stop=n,
                                      colorscale=[[0, light], [0.25, light],
                                                  [0.75, deep], [1, deep]])
                )
        # Keep one hover target and one label per bar.
        fig.add_bar(
            x=[0, 1, 2], y=counts, width=.64, customdata=labels,
            marker_color="rgba(0,0,0,0)", marker_line_width=0,
            text=counts, textposition="outside", cliponaxis=False,
            textfont=dict(size=14, color="#E2E8F0" if dark else "#192B42"),
            hovertemplate="%{customdata} risk<br>%{y} employees<extra></extra>"
        )
        fig.update_layout(title="Test Set Employees by Risk Tier", showlegend=False)
        fig.update_xaxes(range=[-.5, 2.5], tickvals=[0, 1, 2],
                         ticktext=["Low<br>Below 30%", "Medium<br>30% to <60%", "High<br>60% or more"])
        fig.update_yaxes(title="Employees", range=[0, max_val * 1.18])
        _style_chart(
            fig,
            dark,
            height=330,
            top_margin=50,
            left_margin=50,
            bottom_margin=50
        )

        fig.update_yaxes(
            showgrid=True,
            gridcolor="#334155" if dark else "#E9EEF4"
        )

        return [
            dcc.Graph(
                figure=fig,
                config=GRAPH_CONFIG,
                responsive=True,
                className="m2-risk-chart",
                style={"width": "100%"}
            )
        ]

    if tab == "drivers":

        # Sort features by coefficient
        plot_df = COEF_DF.sort_values(
            "log_odds",
            ascending=False
        ).copy()

        # Calculate bar width
        max_value = max(
            plot_df["log_odds"].abs().max(),
            1.5
        )

        rows = []

        for _, row in plot_df.iterrows():

            feature = row["feature"]
            value = row["log_odds"]
            odds_ratio = row["odds_ratio"]

            width = abs(value) / max_value * 50

            # Bar colours and direction
            if value >= 0:
                colour = "#65C3C8"
                left = 50
            else:
                colour = "#FA705F"
                left = 50 - width

            rows.append(
                html.Div([

                    # Feature name
                    html.Div(
                        feature,
                        className="m2-feature-name"
                    ),

                    # Horizontal bar
                    html.Div([

                        html.Div(
                            className="m2-zero-line"
                        ),

                        html.Div(
                            className="m2-driver-bar",
                            title=(
                                f"{feature}\n"
                                f"Log Odds: {value:.4f}\n"
                                f"Odds Ratio: {odds_ratio:.4f}"
                            ),
                            style={
                                "width": f"{width}%",
                                "left": f"{left}%",
                                "backgroundColor": colour
                            }
                        )

                    ], className="m2-bar-track"),

                    # Log Odds
                    html.Div(
                        f"{value:.4f}",
                        className="m2-driver-value"
                    ),

                    # Odds Ratio
                    html.Div(
                        f"{odds_ratio:.4f}",
                        className="m2-driver-value"
                    )

                ], className="m2-driver-row")
            )

        # Integrated chart and table
        return [
            html.Div([

                # Title and legend
                html.Div([

                    html.H3(
                        "Logistic Regression Drivers"
                    ),

                    html.Div([

                        html.Span([
                            html.I(
                                style={
                                    "backgroundColor": "#FA705F"
                                }
                            ),
                            "Lower Risk (-)"
                        ]),

                        html.Span([
                            html.I(
                                style={
                                    "backgroundColor": "#65C3C8"
                                }
                            ),
                            "Higher Risk (+)"
                        ])

                    ], className="m2-driver-legend")

                ], className="m2-driver-heading"),

                # Table header
                html.Div([

                    html.Div("Feature"),
                    html.Div("Log-Odds Coefficient"),
                    html.Div("Log Odds"),
                    html.Div("Odds Ratio")

                ], className="m2-driver-header"),

                # Feature rows
                html.Div(
                    rows,
                    className="m2-driver-body"
                ),

                # Horizontal axis
                html.Div([

                    html.Div(),

                    html.Div([
                        html.Span(
                            f"{tick:g}",
                            style={
                                "left": (
                                    f"{50 + tick / max_value * 50}%"
                                )
                            }
                        )
                        for tick in [-1, -0.5, 0, 0.5, 1]
                    ], className="m2-driver-axis"),

                    html.Div(),
                    html.Div()

                ], className="m2-driver-footer")

            ], className="m2-driver-container")
        ]

    if tab == "watchlist":
        active_high = (
            SCORED_TEST[SCORED_TEST["AttritionFlag"] == 0]
            .sort_values("predicted_prob", ascending=False)
            .head(15)[["EmployeeID", "Department", "JobRole", "OverTimeFlag", "predicted_prob", "risk_tier"]]
            .copy()
        )
        active_high["predicted_prob"] = (active_high["predicted_prob"] * 100).round(2).astype(str) + "%"
        records = cast(list[dict[str, Any]], active_high.to_dict("records"))
        return [
            html.Div(
                style={"marginBottom": "12px"},
                children=[
                    html.H4("Top 15 Active Employees by Predicted Risk", style={"margin": 0, "fontSize": "15px"}),
                    html.P(
                        "Select a column heading to sort. Highlighted rows meet the high-risk threshold.",
                        style={"margin": "4px 0 0 0", "fontSize": "12px", "color": TEXT_MUTED},
                    ),
                ],
            ),
            html.Div(
                _styled_table(
                    records,
                    list(active_high.columns),
                    page_size=15
                ),
                className="m2-watchlist-scroll"
            ),
        ]

    # Default: Overview & ROC
    roc_fig = go.Figure()
    roc_fig.add_trace(
        go.Scatter(
            x=METRICS["fpr"],
            y=METRICS["tpr"],
            mode="lines",
            name=f"Logistic Regression (AUC = {METRICS['roc_auc']:.3f})",
            line={"color": accent, "width": 2.5},
            fill="tozeroy",
            fillcolor="rgba(180,165,255,0.15)" if dark else "rgba(79, 70, 229, 0.08)",
        )
    )
    roc_fig.add_trace(
        go.Scatter(
            x=[0, 1],
            y=[0, 1],
            mode="lines",
            name="Random Baseline",
            line={"dash": "dot", "color": BAR_MID, "width": 1.5},
        )
    )
    roc_fig.update_layout(title="ROC Curve – Employee Attrition Prediction", xaxis_title="False Positive Rate", yaxis_title="True Positive Rate")
    _style_chart(roc_fig, dark, height=370, top_margin=84, left_margin=60, bottom_margin=56)

    # Confusion Matrix - Teal & Coral Design
    cm = METRICS["confusion_matrix"]

    labels = ["Stayed (0)", "Left (1)"]

    # Light Mode and Dark Mode colours
    if dark:
        colours = [
            ["#167D87", "#73443F"],
            ["#B94F43", "#245F65"]
        ]
    else:
        colours = [
            ["#2594B0", "#FFD6CF"],
            ["#FA705F", "#BEE3E6"]
        ]

    # Classification labels
    cell_labels = [
        ["TN", "FP"],
        ["FN", "TP"]
    ]

    descriptions = [
        ["True Negative", "False Positive"],
        ["False Negative", "True Positive"]
    ]

    cm_fig = go.Figure()

    # Create confusion matrix
    cm_fig.add_trace(
        go.Heatmap(
            z=[[0, 1], [2, 3]],
            x=labels,
            y=labels,
            zmin=0,
            zmax=3,
            colorscale=[
                [0.0, colours[0][0]],
                [1/3, colours[0][1]],
                [2/3, colours[1][0]],
                [1.0, colours[1][1]]
            ],
            customdata=cm,
            text=descriptions,
            showscale=False,
            xgap=5,
            ygap=5,
            hovertemplate=(
                "<b>%{text}</b><br>"
                "Actual: %{y}<br>"
                "Predicted: %{x}<br>"
                "Employees: %{customdata}"
                "<extra></extra>"
            )
        )
    )

    # Add numbers and classification labels
    for i in range(2):
        for j in range(2):

            if dark:
                text_colour = "#FFFFFF"
            else:
                text_colour = (
                    "#FFFFFF" if j == 0
                    else "#173642"
                )

            cm_fig.add_annotation(
                x=labels[j],
                y=labels[i],
                text=(
                    f"<b>{cm[i][j]}</b><br>"
                    f"<span style='font-size:12px'>"
                    f"{cell_labels[i][j]}</span>"
                ),
                showarrow=False,
                font=dict(
                    size=23,
                    color=text_colour
                )
            )

    # Chart title and axis labels
    cm_fig.update_layout(
        title="Confusion Matrix (Threshold = 0.50)",
        xaxis_title="Predicted",
        yaxis_title="Actual"
    )

    # Apply dashboard theme
    _style_chart(
        cm_fig,
        dark,
        height=340,
        top_margin=72,
        left_margin=80,
        bottom_margin=56
    )

    # Keep cells square
    cm_fig.update_xaxes(
        showgrid=False,
        zeroline=False,
        showline=False,
        constrain="domain",
        categoryorder="array",
        categoryarray=labels
    )

    cm_fig.update_yaxes(
        showgrid=False,
        zeroline=False,
        showline=False,
        autorange="reversed",
        scaleanchor="x",
        scaleratio=1,
        categoryorder="array",
        categoryarray=labels
    )

    # Display ROC Curve and Confusion Matrix side by side
    roc_fig.update_layout(
        title_text="ROC Curve",
        margin=dict(l=50, r=15, t=86, b=48)
    )

    cm_fig.update_layout(
        title_text="Confusion Matrix (Threshold = 0.50)",
        margin=dict(l=76, r=10, t=55, b=48)
    )

    return [
        html.Div([
            html.Div(
                dcc.Graph(
                    figure=fig,
                    config=GRAPH_CONFIG,
                    responsive=True,
                    style={"width": "100%", "height": "100%"}
                ),
                className="m2-chart-panel"
            )
            for fig in (roc_fig, cm_fig)
        ], className="m2-overview-grid")
    ]