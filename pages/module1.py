"""Dash page for the employee attrition dashboard."""
from pathlib import Path
from html import escape
from math import sin, cos, radians, pi
import sqlite3

import dash
from dash import Input, Output, dcc, html
import pandas as pd
import plotly.express as px

dash.register_page(__name__, path="/module-1", name="Employee Attrition Analysis")

database = Path(__file__).resolve().parent.parent / "hr_project.db"
conn = sqlite3.connect(database.as_uri() + "?mode=ro", uri=True)
try:
    df = pd.read_sql_query("""
        SELECT Department, AttritionFlag, OverTimeFlag, YearsAtCompany, Salary, BusinessTravel
        FROM employee
    """, conn)
finally:
    conn.close()

for col in ["AttritionFlag", "OverTimeFlag", "YearsAtCompany", "Salary"]:
    df[col] = pd.to_numeric(df[col])
df["Service group"] = pd.cut(df.YearsAtCompany, [-1, 2, 5, float("inf")],
                             labels=["0–2 years", "3–5 years", "6+ years"])
df["Salary group"] = pd.qcut(df.Salary, 4, labels=["Q1 Lowest", "Q2", "Q3", "Q4 Highest"])
df["Overtime"] = df.OverTimeFlag.map({1: "Overtime", 0: "No overtime"})
total = len(df)
left = int(df.AttritionFlag.sum())
choices = ["Overall attrition", "Department", "Overtime", "Years of service", "Salary group", "Business travel"]


def summary(column):
    table = df.groupby(column, observed=True)["AttritionFlag"].agg(Employees="size", Left="sum").reset_index()
    table["Rate"] = 100 * table.Left / table.Employees
    return table


labels = ["Overall", "Department", "Overtime", "Years of Service", "Salary", "Business Travel"]
from urllib.parse import quote
PAGE_STYLE = """
.service-report{width:min(1320px,92%);margin:14px auto;color:var(--ink)}
.service-report h1{font-size:30px;margin:0 0 10px;letter-spacing:-.8px}
.service-report #m1-chart-choice{width:100%;display:flex;gap:10px;flex-wrap:wrap;margin-bottom:10px}
.service-report #m1-chart-choice label{position:relative;cursor:pointer;padding:10px 20px;border-radius:28px;background:var(--card);border:1px solid var(--border);font:600 14px "Segoe UI",sans-serif;color:var(--muted)}
.service-report #m1-chart-choice input{position:absolute;opacity:0;width:1px}
.service-report #m1-chart-choice label:has(:checked){background:#246bfd;color:white!important;border-color:#246bfd;box-shadow:0 3px 10px #246bfd33}
.service-report label:focus-within{outline:2px solid var(--teal)}
.service-grid{display:grid;grid-template-columns:7fr 3fr;gap:16px;min-height:430px;height:calc(100dvh - 188px)}
.service-grid section{min-width:0;background:var(--card);border:1px solid var(--border);border-radius:18px;box-shadow:var(--shadow);padding:18px}
.service-grid .service-plot{display:grid;grid-template-rows:minmax(0,1fr) auto;min-height:0;padding:10px 18px 12px}
.service-report #m1-chart-display{position:relative}
.service-report #m1-chart-display>*{position:absolute;inset:0;width:100%;height:100%!important}
.service-grid small{color:var(--muted);font-size:12px}
.service-grid aside{display:grid;grid-template-rows:1fr auto;gap:14px;font-size:14px}
.service-grid h2{font-size:19px;margin:0 0 10px}
.service-grid strong{display:block;font-size:35px;color:var(--blue);margin-bottom:4px}
.service-grid ul{border-top:1px solid var(--border);padding:10px 0 0 18px;font-size:13px;line-height:2}
.service-grid li::marker{color:var(--blue)}
.service-tip{background:var(--teal-tint);border-left:4px solid var(--teal);border-radius:18px;padding:13px 18px;line-height:1.55;font-size:13px}
.service-tip h3{color:var(--teal);margin:0 0 6px;font-size:17px}
@media(max-width:900px){.service-grid{grid-template-columns:1fr;height:auto}.service-plot{height:440px}.service-report #m1-chart-choice label{padding:8px 12px}}
"""

layout = html.Main([
    html.Link(rel="stylesheet", href="data:text/css;charset=utf-8," + quote(PAGE_STYLE)),
    html.H1("Employee Attrition Analysis"),
    dcc.RadioItems(id="m1-chart-choice", options=[dict(label=k,value=v) for k,v in zip(labels,choices)],
                   value="Overall attrition"),
    html.Div([
        html.Section([
            html.Div(id="m1-chart-display"),
            html.Small("Source: Project employee dataset")
        ], className="service-plot"),
        html.Aside([
            html.Section([
                html.H2("💡 Key Insights"),
                html.Strong(id="m1-rate"),

                html.Div(
                    id="m1-caption",
                    style={"color": "var(--muted)"}
                ),

                html.Ul(id="m1-points")
            ]),

            html.Div([
                html.H3("🎯 HR Recommendation"),
                html.Div(id="m1-advice")
            ], className="service-tip")
        ])
    ],className="service-grid")
],className="service-report")

# SVG keeps the square spacing, gradient fills and hover regions together at every size.
def label(x, y, text, size=18, bold=False, anchor="middle"):
    return (f'<text x="{x}" y="{y}" text-anchor="{anchor}" font-size="{size}" '
            f'font-weight="{700 if bold else 400}">{escape(str(text))}</text>')


def tip(text):
    safe = escape(text, quote=True)
    return f'data-tip="{safe}" aria-label="{safe}"'


def legend(x, y, color, text):
    return (f'<rect x="{x}" y="{y-12}" width="24" height="12" fill="{color}"/>'
            + label(x+32, y, text, 15, anchor="start"))


def drawing(title, width, height, content, max_width, theme="light"):
    ink = "#E2E8F0" if theme == "dark" else "#183440"
    surface = "#1E293B" if theme == "dark" else "#FFFFFF"
    content = content.replace('stroke="white"', f'stroke="{surface}"')
    gradients = "".join(
        f'<linearGradient id="{name}" x2="0" y2="1" gradientUnits="objectBoundingBox">'
        f'<stop stop-color="{dark}"/><stop offset="1" stop-color="{light}"/></linearGradient>'
        for name, dark, light in [("teal", "#2594B0", "#BEE3E6"),
                                  ("coral", "#FA705F", "#FAA08F")])
    page = f"""<!doctype html><meta charset="utf-8"><style>
    *{{box-sizing:border-box}}body{{margin:0;font-family:Arial,sans-serif;color:{ink};background:{surface}}}
    svg{{display:block;width:100%;height:100dvh;fill:{ink}}}
        [data-tip]:hover,[data-tip]:focus-visible{{
        stroke:{ink};
        stroke-width:1.6
    }}

    path[data-tip]:focus{{
        outline:none;
    }}

    path[data-tip]:focus-visible{{
        stroke:{ink};
        stroke-width:3;
    }}
    #tip{{position:fixed;pointer-events:none;background:#173543;color:white;font-size:13px;
    padding:8px 10px;border-radius:6px;white-space:pre-line;max-width:96vw}}
    </style><svg viewBox="0 0 {width} {height}" aria-label="{escape(title)}">
    <defs>{gradients}</defs>{content}</svg><div id="tip" hidden></div>"""
    page += """<script>
    const box=document.querySelector('#tip');
    function show(el,x,y){
      if(!el.dataset.tip){box.hidden=true;return}
      box.textContent=el.dataset.tip;box.hidden=false;
      box.style.left=Math.max(0,Math.min(x+12,innerWidth-box.offsetWidth-3))+'px';
      box.style.top=Math.max(0,Math.min(y+12,innerHeight-box.offsetHeight-3))+'px';
    }
    document.addEventListener('pointermove',e=>show(e.target,e.clientX,e.clientY));
    document.documentElement.addEventListener('pointerleave',()=>box.hidden=true);
        document.addEventListener('focusin',e=>{
        if(!e.target.matches(':focus-visible')) return;
        const r = e.target.getBoundingClientRect();
        show(e.target,r.x,r.y);
    });
    document.addEventListener('focusout',()=>box.hidden=true);
    </script>"""
    return html.Iframe(
        title=title,
        srcDoc=page,
        sandbox="allow-scripts",
        style={
            "display": "block",
            "width": "100%",
            "maxWidth": f"{max_width}px",
            "aspectRatio": f"{width} / {height}",
            "height": "100%",
            "border": "0",
            "margin": "0 auto"
        }
    )

def shade(start, end, col):
    return "#" + "".join(f"{round(a+(b-a)*col/9):02x}" for a,b in zip(start,end))


def waffles(salary=False, theme="light"):
    groups = (list(summary("Salary group").itertuples(index=False, name=None)) if salary
              else [("All employees", total, left, 100*left/total)])
    width = 1000 if salary else 510
    height = 395 if salary else 530
    title = "Attrition by Salary Group" if salary else "Overall Employee Attrition"
    parts = [label(width/2, 33, title, 28, True)]
    step, side, top = (20, 14, 87) if salary else (33, 27, 86)
    for i,(name,n,k,pct) in enumerate(groups):
        cx = (i+0.5)*width/len(groups)
        parts.append(label(cx, 70, name if salary else f"{pct:.2f}% attrition rate", 21, salary))
        for j in range(100):
            col, row = j%10, j//10
            departed = j < round(pct)
            count = k if departed else n-k
            status = "Left" if departed else "Stayed"
            color = (shade((251,165,147),(250,108,93),col) if departed
                     else shade((190,227,230),(37,148,176),col))
            x = cx - (9*step+side)/2 + col*step
            y = top + (9-row)*step
            hint = tip(f"{name}\n{status}: {count:,} of {n:,} ({count/n:.2%})")
            focus = 'tabindex="0"' if j in (0,round(pct)) else ''
            parts.append(f'<rect x="{x}" y="{y}" width="{side}" height="{side}" fill="{color}" {hint} {focus}/>')
        if salary:
            parts.append(label(cx,310,f"{pct:.2f}%  ({k:,}/{n:,})",18))
    if salary:
        parts += [legend(378,346,"#FA8070","Left"),legend(475,346,"#55AEBD","Did not leave")]
    else:
        parts += [legend(28,460,"#FA8070",f"Left: {left:,} ({left/total:.2%})"),
                  legend(245,460,"#55AEBD",f"Stayed: {total-left:,} ({1-left/total:.2%})")]
    parts.append(label(width/2,height-18,"Each square represents approximately 1 percentage point.",14))
    return drawing(title,width,height,"".join(parts),1050 if salary else 530,theme)

def point(cx,cy,r,angle):
    a=radians(angle-90)
    return cx+r*cos(a),cy+r*sin(a)


def ring(cx,cy,r,inner,items,group,travel=False):
    # Clockwise sectors start at twelve o'clock.
    n=sum(k for _,k,_ in items)
    start=0
    parts = []
    percentage_labels = []
    for name,k,fill in items:
        if not k:
            continue
        end=start+360*k/n
        x,y=point(cx,cy,r,start)
        u,v=point(cx,cy,r,min(end,start+359.99999))
        a,b=point(cx,cy,inner,min(end,start+359.99999))
        c,d=point(cx,cy,inner,start)
        large=int(end-start>180)
        path=f"M{x},{y} A{r},{r} 0 {large} 1 {u},{v} L{a},{b} A{inner},{inner} 0 {large} 0 {c},{d} Z"
        hint=tip(f"{group}\n{name}: {k:,} of {n:,} ({k/n:.2%})")
        parts.append(f'<path d="{path}" fill="{fill}" stroke="white" stroke-width="2" {hint} tabindex="0"/>')
        if travel:
            mid=(start+end)/2
            radius = (r+inner)/2
            size = 16

            if name == "No Travel":
                radius = radius + 15
                size = 13

            tx, ty = point(cx, cy, radius, mid)

            percentage_labels.append(
                '<g pointer-events="none" fill="#183440">'
                + label(tx, ty+5, f"{k/n:.2%}", size)
                + '</g>'
            )
            tx,ty=point(cx,cy,r+12,mid)
            parts.append(label(tx,ty+3,f"{name} ({k:,})",16,anchor="start" if tx>=cx else "end"))
        start=end
    return "".join(parts + percentage_labels)

def overtime(theme="light"):
    title="Recorded Attrition by Overtime"
    parts=[label(420,38,title,30,True)]
    for name,n,k,pct in summary("Overtime").itertuples(index=False,name=None):
        cx=205 if name=="Overtime" else 635
        parts += [label(cx,94,name,22),
                  ring(cx,245,125,94,[("Left",k,"url(#coral)"),("Did not leave",n-k,"url(#teal)")],name),
                  label(cx,242,f"{pct:.2f}%",40,True),
                  label(cx,276,f"{k:,} of {n:,} left",18)]
    parts += [legend(290,423,"#FA705F","Left"),legend(392,423,"#77BDCA","Did not leave")]
    return drawing(title,840,450,"".join(parts),850,theme)


def travel_counts():

    counts = df.loc[
        df.AttritionFlag == 1,
        "BusinessTravel"
    ].value_counts()

    aliases = {
        "nontravel": "No Travel",
        "notravel": "No Travel",
        "travelfrequently": "Frequent Traveller",
        "frequenttraveler": "Frequent Traveller",
        "frequenttraveller": "Frequent Traveller",
        "travelrarely": "Some Travel",
        "sometravel": "Some Travel"
    }

    buckets = {}

    for raw, n in counts.items():

        key = "".join(
            ch for ch in str(raw).lower()
            if ch.isalpha()
        )

        name = aliases.get(key, str(raw))

        buckets[name] = buckets.get(name, 0) + n

    return buckets


def travel_chart(theme="light"):

    buckets = travel_counts()

    colors = {
        "No Travel": "#FAD5B7",
        "Frequent Traveller": "url(#coral)",
        "Some Travel": "url(#teal)"
    }

    order = list(colors) + [
        name for name in buckets
        if name not in colors
    ]

    items = [
        (name, buckets[name], colors.get(name, "#9B90BB"))
        for name in order
        if name in buckets
    ]

    title = "Recorded Leavers by Business Travel"

    content = (
        label(420, 35, title, 26, True)
        + ring(
            412, 255, 158, 92, items,
            "Share of recorded leavers", True
        )
        + label(
            412, 249,
            f"{sum(buckets.values()):,}", 21
        )
        + label(
            412, 276,
            "Recorded Leavers", 18
        )
    )

    return drawing(
        title, 840, 435, content, 850, theme
    )

def insights(choice):

    # Overall Attrition
    if choice == "Overall attrition":

        return (
            f"{left/total:.2%}",
            "Overall Attrition Rate",
            [
                f"{left:,} employees left the company.",
                f"{total-left:,} employees stayed.",
                f"{(total-left)/total:.2%} of employees stayed."
            ],
            "Review exit interviews and compare attrition across "
            "departments to identify common reasons for leaving."
        )

    # Business Travel
    if choice == "Business travel":

        counts = travel_counts()

        if not left:
            return (
                "—",
                "Share of Leavers",
                ["No departures recorded."],
                "Continue monitoring travel patterns."
            )

        group = max(counts, key=counts.get)

        return (
            f"{counts[group]/left:.2%}",
            f"Share of Leavers · {group}",
            [
                f"{name}: {count:,} of {left:,} leavers."
                for name, count in sorted(
                    counts.items(),
                    key=lambda item: -item[1]
                )
            ],
            "Compare departures with the number of employees "
            "in each travel group before deciding who needs "
            "travel support."
        )

    # Other charts
    column = {
        "Years of service": "Service group"
    }.get(choice, choice)

    table = summary(column).sort_values(
        "Rate", ascending=False
    )

    top = table.iloc[0]
    group = str(top[column])

    points = [
        f"{group}: {int(top.Left):,} of "
        f"{int(top.Employees):,} employees left."
    ]

    # Salary
    if choice == "Salary group":

        points += [
            f"{row[column]}: {row.Rate:.2f}% attrition."
            for _, row in table.iloc[1:].iterrows()
        ]

        points[1:3] = [
            " · ".join(points[1:3]).replace(" attrition.", "")
        ]

        advice = (
            "Compare pay for similar roles across salary groups "
            "and review how employees qualify for raises."
        )

    # Overtime
    elif choice == "Overtime":

        other = table.iloc[1]

        points += [
            f"{other[column]}: {other.Rate:.2f}% attrition.",
            f"The gap is {top.Rate-other.Rate:.2f} "
            "percentage points."
        ]

        advice = (
            "Review shift schedules with employees who work "
            "overtime and check whether busy teams need more staff."
        )

    # Department and Years of Service
    else:

        points += [
            f"{row[column]}: {row.Rate:.2f}% attrition."
            for _, row in table.iloc[1:].iterrows()
        ]

        if choice == "Department":

            advice = (
                f"Review exit interviews in {group} and ask "
                "employees which changes to workload or support "
                "would help them stay."
            )

        else:

            advice = (
                "Schedule check-ins during the first two years "
                "and offer new employees a mentor."
                if group == "0–2 years"
                else f"Ask employees with {group} of service "
                     "about career goals and support needs."
            )

    return (
        f"{top.Rate:.2f}%",
        f"Highest Attrition Rate · {group}",
        points,
        advice
    )


# Update chart, insights and recommendation together
@dash.callback(
    Output("m1-chart-display", "children"),
    Output("m1-rate", "children"),
    Output("m1-caption", "children"),
    Output("m1-points", "children"),
    Output("m1-advice", "children"),
    Input("m1-chart-choice", "value"),
    Input("app-theme", "data")
)
def update_module(choice, theme):

    rate, caption, points, advice = insights(choice)

    return (
        show_chart(choice, theme),
        rate,
        caption,
        [html.Li(p) for p in points],
        advice
    )
def show_chart(choice, theme):
    dark = theme == "dark"
    if choice=="Overall attrition":
        return waffles(theme=theme)
    if choice=="Salary group":
        return waffles(salary=True, theme=theme)
    if choice=="Overtime":
        return overtime(theme=theme)
    if choice=="Business travel":
        return travel_chart(theme=theme)

    if choice == "Years of service":
        import plotly.graph_objects as go
        data = summary("Service group")
        x = data["Service group"].tolist()
        y = data["Rate"].tolist()
        bg = "#1E293B" if dark else "#FFFFFF"
        ink = "#E2E8F0" if dark else "#173642"
        fig = go.Figure(go.Scatter(
            x=x, y=y, mode="lines+markers", fill="tozeroy",
            fillgradient=dict(type="vertical", colorscale=[
                [0, "rgba(190,227,230,0.22)"], [1, "rgba(37,148,176,0.85)"]]),
            line=dict(color="#49C5DA" if dark else "#2594B0", width=3),
            marker=dict(size=9), customdata=data[["Employees","Left"]].values,
            hovertemplate="<b>%{x}</b><br>Total employees: %{customdata[0]:,}<br>"
                          "Employees who left: %{customdata[1]:,}<br>Attrition rate: %{y:.2f}%<extra></extra>"))
        for i, (group, rate) in enumerate(zip(x, y)):
            fig.add_annotation(x=group, y=rate, text=f"{rate:.2f}%", showarrow=False,
                               yanchor="bottom", yshift=14 if i == 1 else 7,
                               font=dict(size=14, color=ink))
        fig.update_layout(title=dict(text="<b>Attrition by Years of Service</b>", x=0.5, xanchor="center",font=dict(size=26)),
                          template="plotly_dark" if dark else "plotly_white",
                          plot_bgcolor=bg, paper_bgcolor=bg, font=dict(family="Arial", color=ink),
                          margin=dict(l=55, r=35, t=65, b=50), showlegend=False)
        fig.update_xaxes(title="Years of service", showgrid=False, range=[-0.18,len(x)-0.82])
        fig.update_yaxes(title="Recorded attrition (%)", range=[0,max(35,max(y)*1.2)],
                         gridcolor="#334155" if dark else "#E5EAF2")
        return dcc.Graph(figure=fig, responsive=True, style={"height":"100%"}, config={"displayModeBar":False})

    column = "Department" if choice == "Department" else "Service group"
    data = summary(column)
    if choice == "Department":
        data = data.sort_values("Rate", ascending=False)
    import plotly.graph_objects as go

    fig = go.Figure()

    bg = "#1E293B" if dark else "#FFFFFF"
    ink = "#E2E8F0" if dark else "#173642"

    # Gradient bars
    for i, rate in enumerate(data["Rate"]):

        fig.add_trace(go.Scatter(
            x=[i-0.28, i-0.28, i+0.28, i+0.28, i-0.28],
            y=[0, rate, rate, 0, 0],
            mode="lines",
            line=dict(width=0),
            fill="toself",
            fillgradient=dict(
                type="vertical",
                colorscale=[
                    [0.00, "#BEE3E6"],
                    [0.25, "#BEE3E6"],
                    [0.75, "#2594B0"],
                    [1.00, "#2594B0"]
                ],
                start=0,
                stop=rate
            ),
            hoverinfo="skip",
            showlegend=False
        ))

        # Percentage labels
        fig.add_annotation(
            x=i,
            y=rate,
            text=f"{rate:.2f}%",
            showarrow=False,
            yshift=15,
            font=dict(
                size=14,
                color=ink
            )
        )

    # Interactive hover
    fig.add_trace(go.Bar(
        x=list(range(len(data))),
        y=data["Rate"],
        width=0.56,
        marker_color="rgba(0,0,0,0)",
        customdata=data[
            ["Department", "Employees", "Left"]
        ].values,
        hovertemplate=(
            "<b>%{customdata[0]}</b><br>"
            "Total employees: %{customdata[1]:,}<br>"
            "Employees who left: %{customdata[2]:,}<br>"
            "Attrition rate: %{y:.2f}%"
            "<extra></extra>"
        ),
        showlegend=False
    ))

    # Chart title and layout
    fig.update_layout(
        title=dict(
            text="<b>Attrition by Department</b>",
            x=0.5,
            xanchor="center",
            font=dict(size=26)
        ),
        template="plotly_dark" if dark else "plotly_white",
        paper_bgcolor=bg,
        plot_bgcolor=bg,
        font=dict(
            family="Arial",
            color=ink
        ),
        margin=dict(l=55, r=35, t=75, b=50),
        showlegend=False
    )

    # X-axis
    fig.update_xaxes(
        tickmode="array",
        tickvals=list(range(len(data))),
        ticktext=data["Department"].tolist(),
        range=[-0.5, len(data)-0.5],
        showgrid=False,
        zeroline=False
    )

    # Y-axis
    fig.update_yaxes(
        title="Recorded attrition rate (%)",
        range=[0, max(data["Rate"])*1.20],
        gridcolor="#334155" if dark else "#E5EAF2",
        zeroline=False
    )
    return dcc.Graph(
        figure=fig,
        responsive=True,
        style={"height": "100%"},
        config={"displayModeBar": False}
    )

