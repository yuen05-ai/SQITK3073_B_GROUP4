"""Module 4. Run app.py from the project root. Reads SQLite without modifying it."""
from pathlib import Path
from contextlib import closing
from urllib.parse import quote
import sqlite3

import dash
from dash import Input, Output, dcc, html
import pandas as pd
import plotly.graph_objects as go

dash.register_page(__name__, path="/labour-market", name="Labour Market")
DB = Path(__file__).resolve().parents[1] / "hr_project.db"
TABS = ["Labour Market", "Economic Trends", "Salary Benchmark", "Integrated Analysis"]
LABELS = {
    "u_rate": "Unemployment rate", "p_rate": "Participation rate",
    "lf_employed": "Employed persons", "lf_unemployed": "Unemployed persons",
    "inflation_rate": "Inflation rate", "gdp_growth": "GDP growth"
}
ADVICE = {
    "u_rate": "Compare applications per vacancy and time to hire before changing recruitment targets.",
    "p_rate": "Check which applicant groups your job adverts reach before expanding recruitment channels.",
    "lf_employed": "Compare national employment trends with hiring demand in your sector when planning headcount.",
    "lf_unemployed": "Review qualified applications per vacancy. National totals do not show which skills are available locally.",
    "inflation_rate": "Compare annual pay increases with inflation to assess changes in employees’ purchasing power.",
    "gdp_growth": "Check your sector’s hiring demand and the company’s sales outlook before revising staffing plans."
}
CSS = """
#ia-view .m5cards strong{font-size:clamp(17px,1.55vw,24px)}
#ia-view .m5grid>section{grid-template-rows:auto auto auto;gap:10px}
#ia-view .m5grid{align-items:stretch}
#ia-view .m5controls h2{font-size:17px}
#ia-view aside{min-width:0}
.ia-table{overflow-x:auto}
.ia-table table{border-collapse:collapse;width:100%;font-size:14px;font-variant-numeric:tabular-nums}
.ia-table th,.ia-table td{text-align:right;padding:clamp(7px,1.1vh,14px) 7px;border-bottom:1px solid var(--border)}
.ia-table th{color:var(--muted);background:var(--bg)}
.ia-table th:first-child,.ia-table td:first-child{text-align:left}
.ia-table td:nth-child(3){color:var(--blue);font-weight:700}
.ia-table tr:hover{background:var(--bg)}
@media(max-width:550px){#ia-view .m5cards{gap:7px}#ia-view .m5cards label{font-size:12px;padding:8px}#ia-view .m5cards strong{font-size:15px}.ia-table table{font-size:12px}}

#kl-view .m5grid>section{grid-template-rows:auto auto auto;gap:8px}
#kl-view .m5grid{align-items:stretch}
@media(max-width:550px){#kl-view .m5cards{gap:7px}#kl-view .m5cards label{font-size:12px;padding:9px}#kl-view .m5cards small{font-size:11px}#kl-view .m5box{padding:10px}}
.m5{width:min(1320px,92%);margin:20px auto;color:var(--ink)}
.m5 h1{
    font-size:30px !important;
    font-weight:700;
    margin:0 0 10px !important;
    letter-spacing:-.8px;
}
.m5 h2{font-size:19px;margin:0}
.m5nav,.m5row,.m5controls,.m5period{display:flex;align-items:center;gap:10px;flex-wrap:wrap}
.m5row{justify-content:space-between;margin-bottom:14px}
.m5 label{cursor:pointer;position:relative;font-weight:600}
.m5 input{position:absolute;opacity:0;width:1px}
.m5 label:has(:focus-visible){outline:2px solid var(--teal);outline-offset:2px}
.m5nav label{background:var(--card);border:1px solid var(--border);color:var(--muted);border-radius:24px;padding:10px 19px;font-size:14px}
.m5nav label:has(:checked){background:#246bfd;color:white!important;border-color:#246bfd}
.m5 small,.m5date{color:var(--muted);font-size:13px}
.m5cards{display:grid;grid-template-columns:repeat(auto-fit,minmax(205px,1fr));gap:14px;margin-bottom:16px}
.m5cards label,.m5box{display:block;padding:17px 20px;background:var(--card);border-radius:16px;box-shadow:var(--shadow);border:1px solid var(--border);min-width:0}
.m5cards label{--accent:var(--teal)}.m5cards label:has(.purple){--accent:var(--purple)}.m5cards label:has(.blue){--accent:var(--blue)}.m5cards label:has(.coral){--accent:var(--coral)}
.m5cards label{font-size:14px;border-top:4px solid var(--accent)}
.m5cards label:has(:checked){box-shadow:0 0 0 2px var(--accent)}
.m5cards strong{display:block;font-size:clamp(23px,2vw,31px);margin:6px 0;color:var(--accent)}
.m5cards small{font-weight:400}
.m5grid{display:grid;grid-template-columns:minmax(0,2.4fr) minmax(290px,1fr);gap:16px}
.m5controls{justify-content:space-between}
.m5period{background:var(--bg);border-radius:10px;padding:4px;gap:0}
.m5period label{padding:6px 10px;color:var(--muted);font-size:13px;border-radius:7px}
.m5period label:has(:checked){background:var(--card);color:var(--blue);box-shadow:var(--shadow)}
.m5 aside{display:flex;flex-direction:column;gap:14px}
.m5 .notes{flex:1}
.m5 li{margin:13px 0;line-height:1.5}
.m5 ul{padding-left:18px;font-size:15px}
.m5 li::marker{color:var(--blue)}
@media(max-width:960px){.m5grid{grid-template-columns:1fr}.m5cards{grid-template-columns:1fr 1fr}.m5cards label{padding:12px}.m5box{padding:14px}.m5cards strong{font-size:20px}}
@media(min-width:961px){
 .m5{height:calc(100dvh - 98px);margin:10px auto;display:flex;flex-direction:column}
 .m5 h1{margin:0 0 8px;font-size:clamp(23px,3.5vh,30px)}
 .m5row{margin-bottom:10px}
 .m5nav label{padding:7px 15px}
 .m5cards{gap:12px;margin-bottom:12px}
 .m5cards label{padding:clamp(7px,1.35vh,15px) 16px}
 .m5cards strong{margin:3px 0;font-size:clamp(22px,3.5vh,30px)}
 #m5-panel:not([hidden]){flex:1;display:flex;flex-direction:column;min-height:0}
 .m5grid{flex:1;min-height:0;gap:12px}
 .m5grid>section{display:grid;grid-template-rows:auto minmax(220px,1fr) auto}
 .m5plot{position:relative}
 #m5-graph{position:absolute;inset:0;height:100%!important;width:100%}
 .m5box,.m5 .tip5{padding:clamp(10px,1.8vh,18px) 16px}
 .m5 aside{gap:10px}
 .m5 ul{margin:8px 0 0}
 .m5 li{margin:8px 0;line-height:1.4}
 .m5 #m5-source{font-size:12px}
}
@media(min-width:961px) and (max-height:720px){
 .m5{margin:6px auto;height:calc(100dvh - 90px);width:min(1350px,95%)}
 .m5 h1{font-size:22px;margin-bottom:5px}
 .m5 h2{font-size:16px}
 .m5row,.m5cards{margin-bottom:8px}
 .m5nav label{padding:6px 13px;font-size:13px}
 .m5cards label{padding:6px 13px;font-size:13px}
 .m5cards strong{font-size:21px;margin:1px 0}
 .m5 li,.m5 .tip5{font-size:13px;line-height:1.35}
 .m5 li{margin:5px 0}
 .m5box,.m5 .tip5{padding:9px 13px}
 .m5 .tip5 h2{margin-bottom:4px}
 .m5period label{padding:4px 8px}
}
"""
def read_table(monthly):
    table = "labour_market" if monthly else "economic_indicators"
    key = "date" if monthly else "year"
    with closing(sqlite3.connect(DB.as_uri()+"?mode=ro", uri=True)) as con:
        d = pd.read_sql_query(f"SELECT * FROM {table} ORDER BY {key}", con)
    if monthly:
        d.date = pd.to_datetime(d.date)
    if len(d)<2:
        raise ValueError("Insufficient history")
    return d

def fmt(k, v):
    if k.startswith("lf_"):
        return f"{v*1000:,.0f}"
    return f"{v:.1f}%" if k in ("u_rate","p_rate") else f"{v:.2f}%"

def change(k, delta):
    if k.startswith("lf_"):
        return f"{abs(delta)*1000:,.0f} people"
    return f"{abs(delta):.2f}".rstrip("0").rstrip(".") + " pp"

def period(d, i, monthly):
    return d.date.iloc[i].strftime("%b %Y") if monthly else str(d.year.iloc[i])

def panel():
    return html.Div([
        html.Div(id="m5-picker"),
        html.Div([
            html.Section([
                html.Div([html.H2(id="m5-title"),dcc.RadioItems(id="m5-range",className="m5period")],className="m5controls"),
                html.Div(dcc.Graph(id="m5-graph",responsive=True,style={"height":"clamp(310px,42vh,470px)"},config={"displayModeBar":False}),className="m5plot"),
                html.Small(id="m5-source")
            ],className="m5box"),
            html.Aside([
                html.Section([html.H2("Key Insights"),html.Ul(id="m5-notes")],className="m5box notes"),
                html.Section([
                    html.H2("HR Recommendation"),
                    html.Div(id="m5-advice")
                ], id="m5-recommendation", className="m5box tip5")
            ])
        ],className="m5grid")
    ],id="m5-panel")

# Salary Benchmark. Read the local snapshot only, without running the scraper.
DEPTS = ["All departments", "Sales", "Human Resources", "Technology"]


def rm(amount):
    return f"RM {amount:,.0f}"


def salary_layout():
    try:
        with closing(sqlite3.connect(DB.as_uri() + "?mode=ro", uri=True)) as con:
            data = pd.read_sql_query("""
                SELECT department, role, low, average, high, pay_status, retrieved_at
                FROM salary_benchmark
                WHERE location='Kuala Lumpur' AND currency='MYR' AND pay_period='month'
                ORDER BY department, role
            """, con)
        if data.empty:
            raise ValueError("No matching rows")
        stamp = pd.to_datetime(data.retrieved_at, utc=True).max()
        updated = stamp.tz_convert("+08:00").strftime("%d %b %Y, %H:%M MYT")
    except (sqlite3.Error, pd.errors.DatabaseError, ValueError, KeyError, ImportError):
        return html.Section([html.H2("Salary Benchmark"),
            html.P("No usable KL salary snapshot. Run module4/salary_storage.py and reopen this tab.")],
            className="m5box"), ""

    # Each included role has the same weight. A mapping flag concerns internal joins only.
    cards = []
    for name, accent in zip(DEPTS, ["teal", "blue", "purple", "coral"]):
        group = data if name == DEPTS[0] else data[data.department == name]
        valid = group[group.pay_status == "range_ok"]
        value = rm(valid.average.mean()) if len(valid) else "—"
        label = html.Span([name, html.Strong(value),
            html.Small(f"Mean of {len(valid)}/{len(group)} role averages")], className=accent)
        cards.append(dict(label=label, value=name))

    content = html.Div([
        dcc.Store(id="kl-data", data=data.to_dict("records")),
        dcc.RadioItems(id="kl-dept", options=cards, value=DEPTS[0], className="m5cards"),
        html.Div([
            html.Section([
                html.Div([html.H2("Kuala Lumpur · RM/month"),
                    dcc.RadioItems(id="kl-mode", options=["Average pay", "Pay range"],
                                   value="Average pay", className="m5period")], className="m5controls"),
                dcc.Graph(id="kl-plot", responsive=True, config={"displayModeBar": False},
                          style={"height":"clamp(355px, 44vh, 540px)", "minWidth":0}),
                html.Small("Source: AJobThing · Monthly total pay · * Pending review, excluded from calculations")
            ], className="m5box"),
            html.Aside([
                html.Section([html.H2("Key Insights"), html.Ul(id="kl-notes")], className="m5box notes"),
                html.Section([html.H2("HR Recommendation"), html.Div(id="kl-advice")],
                             className="m5box tip5", style={"--rec-color":"var(--teal)"})
            ])
        ], className="m5grid")
    ], id="kl-view")
    return content, "Retrieved " + updated


@dash.callback(Output("kl-plot","figure"), Output("kl-notes","children"), Output("kl-advice","children"),
               Input("kl-dept","value"), Input("kl-mode","value"), Input("kl-data","data"),
               Input("app-theme","data"), prevent_initial_call=False)
def draw_salary(dept, mode, records, theme):
    if not records or not dept:
        raise dash.exceptions.PreventUpdate
    frame = pd.DataFrame(records)
    if dept != DEPTS[0]:
        frame = frame[frame.department == dept]
    valid = frame[frame.pay_status == "range_ok"].sort_values("average", ascending=False)
    flagged = frame[frame.pay_status != "range_ok"]
    dark = theme == "dark"
    ink, grid = ("#e2e8f0","#405169") if dark else ("#173642","#e5eaf2")
    colors = dict(zip(DEPTS[1:], ["#83adff","#bba5ff","#5dd5c4"] if dark
                      else ["#246bfd","#7955d9","#098778"]))
    fig = go.Figure()
    labels = []
    ranges = mode == "Pay range"
    for i, row in enumerate(pd.concat([valid, flagged]).itertuples()):
        review = row.pay_status != "range_ok"
        color = ("#ffad86" if dark else "#b34818") if review else colors[row.department]
        name = row.role.replace("Human Resource Executive","HR Executive").replace("Machine Learning Engineer","Machine Learning<br>Engineer")
        labels.append(name + (" *" if review else ""))
        hover = (f"<b>{row.role}</b><br>{row.department} · KL<br>Low {rm(row.low)}"
                 f"<br>Average {rm(row.average)}<br>High {rm(row.high)}"
                 + ("<br>Pending review" if review else "") + "<extra></extra>")
        left = row.low if ranges else 0
        end = row.high if ranges else row.average
        fig.add_bar(y=[i], x=[end-left], base=[left], orientation="h", width=.32 if ranges else .54,
                    marker_color=color, opacity=.58 if ranges or review else .95, hovertemplate=hover,
                    text=[f"{left:,}–{end:,}" if ranges else f"{end:,}"], textposition="outside",
                    textfont=dict(color=ink,size=12), cliponaxis=False)
        if ranges:
            fig.add_scatter(x=[row.average], y=[i], mode="markers", hovertemplate=hover,
                            marker=dict(size=11, color=color, line=dict(width=1.5,color=ink)))
    fig.update_layout(template="plotly_dark" if dark else "plotly_white", showlegend=False,
        paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)", font=dict(color=ink),
        margin=dict(l=4,r=96 if ranges else 52,t=12,b=32), barmode="overlay",
        hoverlabel=dict(bgcolor="#173642",font_color="white"))
    fig.update_yaxes(tickmode="array", tickvals=list(range(len(labels))), ticktext=labels,
        range=[len(labels)-.5,-.5], automargin=True, showgrid=False, zeroline=False, tickfont_size=11)
    fig.update_xaxes(rangemode="tozero", tickformat=",.0f", nticks=5, gridcolor=grid, zeroline=False)
    notes = []
    advice = "Check the salary source before setting a hiring budget."
    if len(valid):
        key = valid.high - valid.low if ranges else valid.average
        top = valid.loc[key == key.max(), "role"].tolist()
        names = " and ".join(top) if len(top) <= 2 else f"{len(top)} roles"
        notes.append(("Widest pay range" if ranges else "Highest average pay") +
                     f" · {names} ({rm(key.max())}).")
        notes.append(f"{len(valid)} of {len(frame)} roles included. " +
                     ("Dots show average pay." if ranges else "Each role has equal weight."))
        advice = (f"Compare experience levels for {top[0]} before setting the offer range."
                  if ranges else f"Use {rm(key.max())} as a starting point for the {top[0]} monthly hiring budget. Check base pay and allowances separately.")
    for row in flagged.itertuples():
        reason = "average equals the lower bound" if row.average == row.low else "check source figures"
        notes.append(f"{row.role} excluded from calculations · {reason}.")
    if len(flagged):
        advice += f" Verify {flagged.iloc[0].role} pay with another source before using it."
    return fig, [html.Li(item) for item in notes], advice


# Tab 4. Aggregate each source at the level used for comparison.
def annual_data():
    months = read_table(True)
    months["year"] = months.date.dt.year
    months["month"] = months.date.dt.month
    # Reject incomplete years, repeated months and missing values.
    monthly = months.groupby("year").agg(
        rows=("date","size"), periods=("month","nunique"),
        u_count=("u_rate","count"), p_count=("p_rate","count"),
        unemployment=("u_rate","mean"), participation=("p_rate","mean"))
    complete = monthly[["rows","periods","u_count","p_count"]].eq(12).all(axis=1)
    econ = read_table(False)[["year","gdp_growth","inflation_rate"]].dropna()
    result = monthly.loc[complete].reset_index().merge(
        econ, how="inner", on="year", validate="one_to_one").sort_values("year")
    if len(result) < 2:
        raise ValueError("Need at least two complete years")
    return result


def role_data():
    # Keep the nine external roles, including unmatched and flagged benchmarks.
    with closing(sqlite3.connect(DB.as_uri()+"?mode=ro", uri=True)) as con:
        return pd.read_sql_query("""
            WITH staff AS (
              SELECT Department, JobRole, COUNT(*) AS n, SUM(AttritionFlag) AS departures
              FROM employee GROUP BY Department, JobRole
            )
            SELECT b.department, b.role, b.average, b.pay_status, b.retrieved_at,
                   s.n, s.departures
            FROM salary_benchmark b LEFT JOIN staff s
              ON s.Department = b.department AND s.JobRole = b.internal_role
              AND b.mapping_status = 'title_match'
            WHERE b.location='Kuala Lumpur' AND b.currency='MYR' AND b.pay_period='month'
            ORDER BY b.department, b.role
        """, con)


def pay_groups():
    with closing(sqlite3.connect(DB.as_uri()+"?mode=ro", uri=True)) as con:
        staff = pd.read_sql_query("""
          SELECT Department AS dept, JobRole AS role, Salary AS pay, AttritionFlag AS left_flag
          FROM employee WHERE Salary > 0 AND AttritionFlag IN (0,1)
        """, con)
    # Calculate the internal median separately for each department and job title.
    staff["median"] = staff.groupby(["dept","role"]).pay.transform("median")
    staff["below"] = staff.pay < staff["median"]
    return staff


def analysis_layout():
    cards = []
    for key, title, subtitle, accent in [
        ("growth","GDP growth","Unemployment","teal"),
        ("prices","Inflation","Participation","purple"),
        ("roles","Role benchmarks","Attrition by role","blue"),
        ("pay","Internal pay","Attrition by pay group","coral")]:
        cards.append(dict(value=key,label=html.Span([
            html.Small("Malaysia" if key in ("growth","prices") else
                       "Company & KL" if key=="roles" else "Company only"),
            html.Strong(title), subtitle],className=accent)))
    return html.Div([
        dcc.RadioItems(id="ia-choice",options=cards,value="growth",className="m5cards"),
        html.Div([
            html.Section([
                html.Div([html.H2(id="ia-title"),
                          html.Div(dcc.RadioItems(id="ia-years",options=["5Y","10Y","All"],
                                    value="All",className="m5period"),id="ia-time"),
                          html.Div(dcc.RadioItems(id="ia-dept",options=[
                              {"label":short,"value":full} for full,short in zip(DEPTS,["All","Sales","HR","Tech"])],
                              value=DEPTS[0],className="m5period"),id="ia-group",hidden=True)
                ],className="m5controls"),
                html.Div(id="ia-chart",style={"minWidth":0}),
                html.Small(id="ia-source")
            ],className="m5box"),
            html.Aside([
                html.Section([html.H2("Key Insights"),html.Ul(id="ia-insights")],className="m5box notes"),
                html.Section([html.H2("HR Recommendation"),html.Div(id="ia-action")],
                             className="m5box tip5",id="ia-rec")
            ])
        ],className="m5grid")
    ],id="ia-view")


def ia_graph(fig, dark):
    fig.update_layout(template="plotly_dark" if dark else "plotly_white",
        paper_bgcolor="rgba(0,0,0,0)",plot_bgcolor="rgba(0,0,0,0)",
        font=dict(color="#e2e8f0" if dark else "#173642",family="Segoe UI"),
        margin=dict(l=10,r=16,t=18,b=10), showlegend=False,
        hoverlabel=dict(bgcolor="#173642",font_color="white"))
    fig.update_yaxes(automargin=True,gridcolor="#405169" if dark else "#e5eaf2")
    fig.update_xaxes(automargin=True,showgrid=False)
    return dcc.Graph(figure=fig,responsive=True,style={"height":"clamp(335px,42vh,510px)"},
                     config={"displayModeBar":False})


def macro_view(key, span, dark):
    from plotly.subplots import make_subplots
    data = annual_data()
    if span != "All":
        data = data.tail(int(span[:-1]))
    growth = key == "growth"
    x, y, a, b = (("gdp_growth","unemployment","GDP growth","Unemployment")
                  if growth else ("inflation_rate","participation","Inflation","Participation"))
    cols = ["#5dd5c4","#b19aef"] if dark else ["#087e75","#7955d9"]
    fig = make_subplots(rows=2,cols=1,shared_xaxes=True,vertical_spacing=.12)
    for i,(field,label) in enumerate([(x,a),(y,b)]):
        fig.add_scatter(x=data.year,y=data[field],mode="lines+markers",name=label,
            line=dict(color=cols[i],width=3),marker=dict(size=7),connectgaps=False,
            hovertemplate="%{x} · "+label+" %{y:.2f}%<extra></extra>",row=i+1,col=1)
        fig.update_yaxes(title_text=label+" (%)",tickformat=".1f",nticks=5,row=i+1,col=1)
    fig.update_xaxes(tickformat="d",dtick=2 if len(data)>10 else 1,tick0=int(data.year.min()))
    last = data.iloc[-1]
    corr = data[x].corr(data[y])
    notes = [f"{int(last.year)} · {a} {last[x]:.2f}% and {b.lower()} {last[y]:.2f}%.",
             f"{len(data)} complete years · Pearson r = {corr:+.2f}." if pd.notna(corr)
             else "Correlation is undefined for a constant series.",
             "The two charts use separate scales. Co-movement does not establish cause."]
    if growth:
        action = ("Check time to fill and declined offers before widening recruitment channels."
                  if last[y]<data[y].median() else "Compare qualified applications per vacancy across departments before revising hiring targets.")
    else:
        action = f"Compare pay increases with {last[x]:.2f}% inflation in {int(last.year)}. Check applicant reach separately."
    return (f"{a} & {b.lower()} · {data.year.min()}–{data.year.max()}",ia_graph(fig,dark),notes,action,
            "World Bank · Annual rates | OpenDOSM · Simple mean of 12 monthly rates per year")


def role_view(dept):
    d = role_data()
    if dept != DEPTS[0]:
        d = d[d.department==dept]
    if d.empty:
        raise ValueError("No roles")
    rows = []
    for r in d.itertuples():
        matched = pd.notna(r.n) and r.n>0
        cells = [r.role, f"{int(r.departures)}/{int(r.n)}" if matched else "Unmapped",
                 f"{100*r.departures/r.n:.1f}%" if matched else "—",
                 rm(r.average) if r.pay_status=="range_ok" else "Review"]
        rows.append(html.Tr([html.Td(c) for c in cells]))
    chart = html.Div(html.Table([
        html.Thead(html.Tr([html.Th(c) for c in ["Job role","Left / total","Attrition","KL / month"]])),
        html.Tbody(rows)]),className="ia-table")
    good = d[d.n.notna() & (d.pay_status=="range_ok")]
    notes = [f"{len(good)} of {len(d)} roles have both a title match and a KL figure that passed range checks.",
             "Counts cover the same department and title only. Unmapped roles have no confirmed internal match.",
             "KL pay is external context. Company pay units and market comparability are unverified."]
    action = "Confirm job responsibilities before mapping titles."
    if len(good):
        top = good.loc[good.departures.idxmax()]
        action = f"Review exit feedback for {top.role} ({int(top.departures)} departures). Confirm local pay and seniority before comparing offers."
    date = pd.to_datetime(d.retrieved_at,utc=True).max().tz_convert("+08:00").strftime("%d %b %Y")
    return ("Recorded exits & KL pay",chart,notes,action,
            f"Employee records | AJobThing · RM/month · Retrieved {date} · Review = pay pending verification")


def internal_view(dept,dark):
    d = pay_groups()
    if dept != DEPTS[0]:
        d = d[d.dept==dept]
    g = d.groupby("below").left_flag.agg(["sum","size","mean"]).reindex([True,False])
    if g["size"].isna().any():
        raise ValueError("Empty group")
    rates = 100*g["mean"]
    labels = ["Below median","At or above median"]
    fig = go.Figure(go.Bar(x=labels,y=rates.tolist(),width=.5,
        marker_color=["#ff938b","#5dd5c4"] if dark else ["#d0574c","#087e75"],
        text=[f"{rate:.1f}%" for rate in rates],textposition="outside",
        hovertemplate="%{x}<br>Attrition %{y:.2f}%<extra></extra>"))
    fig.update_yaxes(range=[0,max(5,rates.max()*1.32)],ticksuffix="%",title_text="Recorded attrition")
    gap = rates.iloc[0]-rates.iloc[1]
    notes = [f"{name} · {int(row['sum'])} of {int(row['size'])} left." for name,(_,row) in zip(labels,g.iterrows())]
    notes.append(f"Below minus at/above · {gap:+.2f} percentage points. This comparison does not control for tenure or seniority.")
    return ("Attrition by relative pay",ia_graph(fig,dark),notes,
            "Review tenure, overtime and exit feedback in the higher-rate group before allocating retention funds."
            if abs(gap)>.01 else "Compare workload and promotion history across teams.",
            "Employee records only · Median within each department and job title · Pooled employee rates")


@dash.callback(Output("ia-title","children"),Output("ia-chart","children"),
               Output("ia-insights","children"),Output("ia-action","children"),
               Output("ia-source","children"),Output("ia-time","hidden"),Output("ia-group","hidden"),
               Output("ia-rec","style"),Input("ia-choice","value"),Input("ia-years","value"),
               Input("ia-dept","value"),Input("app-theme","data"))
def draw_analysis(key,span,dept,theme):
    macro = key in ("growth","prices")
    dark = theme=="dark"
    try:
        if macro:
            result = macro_view(key,span,dark)
        elif key=="roles":
            result = role_view(dept)
        else:
            result = internal_view(dept,dark)
        title,chart,notes,action,source = result
    except (sqlite3.Error,pd.errors.DatabaseError,ValueError,KeyError):
        title,chart,notes,source = "Data unavailable",html.P("Check the selected data source."),[], ""
        action = ("Run module4/salary_storage.py to populate the KL snapshot." if key=="roles"
                  else "Check hr_project.db for complete records.")
    accent = dict(growth="teal",prices="purple",roles="blue",pay="coral")[key]
    return title,chart,[html.Li(t) for t in notes],action,source,not macro,macro,{"--rec-color":f"var(--{accent})"}


layout = html.Main([
    html.Link(rel="stylesheet",href="data:text/css;charset=utf-8,"+quote(CSS)),
    html.H1("Labour Market Intelligence"),
    html.Div([dcc.RadioItems(id="m5-tab",options=TABS,value=TABS[0],className="m5nav"),
              html.Small(id="m5-date")],className="m5row"),
    html.Div(id="m5-extra"),panel()
],className="m5")

@dash.callback(Output("m5-picker","children"),
               Output("m5-range","options"),Output("m5-range","value"),
               Output("m5-date","children"),Output("m5-panel","hidden"),
               Output("m5-extra","children"),Input("m5-tab","value"))
def select_tab(tab):
    def hide(content):
        return dcc.RadioItems(id="m5-ind",options=[],value=None),[],None,"",True,content
    if tab in TABS[2:]:
        if tab == TABS[2]:
            content, stamp = salary_layout()
            hidden = list(hide(content))
            hidden[3] = stamp
            return tuple(hidden)
        return hide(analysis_layout())
    monthly = tab==TABS[0]
    try:
        d=read_table(monthly)
    except (sqlite3.Error,pd.errors.DatabaseError,ValueError):
        script = "opendosm_api.py" if monthly else "worldbank_api.py"
        return hide(html.P(f"Data unavailable. Check hr_project.db and run {script}."))
    keys = list(LABELS)[:4] if monthly else list(LABELS)[4:]
    cards=[]
    for k,accent in zip(keys,["teal","purple","blue","coral"] if monthly else ["purple","teal"]):
        if k not in d or d[k].tail(2).isna().any():
            continue
        v=d[k].iloc[-1]
        delta=round(v-d[k].iloc[-2],8)
        msg=("Up " if delta>0 else "Down ")+change(k,delta) if delta else "No change"
        cards.append(dict(value=k,label=html.Span([LABELS[k],html.Strong(fmt(k,v)),html.Small(msg)],className=accent)))
    if not cards:
        return hide(html.P("No complete indicators available."))
    ranges=["12M","36M","60M","All"] if monthly else ["5Y","10Y","All"]
    caption=f"{period(d,-1,monthly)} vs {period(d,-2,monthly)}"
    picker=html.Div(dcc.RadioItems(id="m5-ind",options=cards,value=cards[0]["value"],className="m5cards"),key=tab)
    return picker,ranges,"All",caption,False,None

@dash.callback(Output("m5-graph","figure"),Output("m5-title","children"),
               Output("m5-notes","children"),Output("m5-advice","children"),
               Output("m5-source", "children"),
               Output("m5-recommendation", "style"),
               Input("m5-ind", "value"),
               Input("m5-range","value"),Input("app-theme","data"))
def draw(k, span, theme):
    if not k or not span:
        raise dash.exceptions.PreventUpdate
    monthly=k not in ("inflation_rate","gdp_growth")
    d=read_table(monthly)
    if span!="All":
        d=d.tail(int(span[:-1]))
    d=d.reset_index(drop=True)
    dark=theme=="dark"
    ink,grid=("#e2e8f0","#405169") if dark else ("#173642","#e5eaf2")
    purple=k in ("p_rate","inflation_rate")
    line=("#b19aef" if dark else "#7955D9") if purple else ("#5dd5c4" if dark else "#2594B0")
    count=k.startswith("lf_")
    y=d[k]*(1000 if count else 1)
    fig=go.Figure()
    high=y[y==y.max()].index[-1]
    low=y.idxmin()
    if monthly:
        x=d.date
        if k == "lf_employed":
            line = "#83ADFF" if dark else "#246BFD"
        elif k == "lf_unemployed":
            line = "#FF938B" if dark else "#FA705F"
        rgb = ",".join(str(int(line[i:i+2], 16)) for i in (1, 3, 5))
        bottom=y.min()-max((y.max()-y.min())*.22,100 if count else .12)
        top=y.max()+max((y.max()-y.min())*.34,100 if count else .12)
        fig.add_scatter(x=x,y=y,mode="lines",line=dict(color=line,width=2.6),
            fill="tozeroy",fillgradient=dict(type="vertical",start=bottom,stop=y.max(),
            colorscale=[[0,f"rgba({rgb},0.02)"],[1,f"rgba({rgb},0.45)"]]),
            hovertemplate="%{x|%b %Y}<br>"+("%{y:,.0f}" if count else "%{y:.1f}%")+"<extra></extra>")
        peak=x.iloc[high]
        fig.add_shape(type="line",x0=peak,x1=peak,y0=bottom,y1=y.max(),
                      line=dict(color="#f26b4f",width=1.4,dash="dot"))
        fig.add_scatter(x=[peak],y=[y.max()],mode="markers",marker=dict(size=10,color="#f26b4f"),hoverinfo="skip")
        fig.add_annotation(x=peak,y=y.max(),showarrow=False,yshift=10,yanchor="bottom",
            xanchor="right" if high>=len(d)*.88 else ("left" if high<len(d)*.12 else "center"),
            text=f"<b>{fmt(k,d[k].iloc[high])}</b><br>{period(d,high,True)}",font=dict(color="#ff907a" if dark else "#c44529",size=13))
        fig.update_xaxes(tickformat="%b<br>%Y" if len(d)<=36 else "%Y",nticks=9,
                         range=[x.min()-pd.Timedelta(days=5),x.max()+pd.Timedelta(days=5)])
        fig.update_yaxes(range=[bottom,top],tickformat=",.0f" if count else ".1f")
        source="OpenDOSM"
    else:
        x=d.year.tolist()
        bottom=min(0,y.min())-max(1,(y.max()-y.min())*.14)
        top=max(0,y.max())+max(1,(y.max()-y.min())*.14)
        for year,v in zip(x,y):
            shades=["#B19AEF","#7955D9"] if purple else ["#79C3CE","#2594B0"]
            if v<0:
                shades=["#FA705F","#FFA294"]
            if v:
                fig.add_scatter(x=[year-.33,year-.33,year+.33,year+.33],y=[0,v,v,0],
                    mode="lines",line=dict(width=0),fill="toself",hoverinfo="skip",
                    fillgradient=dict(type="vertical",start=min(0,v),stop=max(0,v),
                    colorscale=[[0,shades[0]],[1,shades[1]]]))
        fig.add_bar(x=x,y=y,width=.66,marker_color="rgba(0,0,0,0)",
            texttemplate="%{y:.2f}%",textposition="outside",textfont=dict(color=ink,size=11),
            hovertemplate="%{x}<br>%{y:.2f}%<extra></extra>")
        fig.update_xaxes(tickmode="array",tickvals=x,range=[min(x)-.65,max(x)+.65],tickangle=-45 if len(x)>10 else 0)
        fig.update_yaxes(range=[bottom,top],zeroline=True,zerolinecolor=ink)
        source="World Bank · World Development Indicators"
    fig.update_xaxes(showgrid=False,automargin=True)
    fig.update_yaxes(gridcolor=grid,automargin=True,ticksuffix="" if count else "%")
    fig.update_layout(template="plotly_dark" if dark else "plotly_white",
        plot_bgcolor="rgba(0,0,0,0)",paper_bgcolor="rgba(0,0,0,0)",
        font=dict(family="Arial",color=ink),margin=dict(l=30,r=16,t=10,b=28),showlegend=False,
        hovermode="x" if monthly else "closest",hoverlabel=dict(bgcolor="#173642",font_color="white"))
    delta=round(d[k].iloc[-1]-d[k].iloc[-2],8)
    move=("rose by " if delta>0 else "fell by ")+change(k,delta) if delta else "was unchanged"
    notes=[f"{LABELS[k]} {move} in {period(d,-1,monthly)}." if not count else
           f"The number of {LABELS[k].lower()} {move} in {period(d,-1,monthly)}.",
           f"Highest in view: {fmt(k,d[k].iloc[high])} ({period(d,high,monthly)}).",
           f"Lowest in view: {fmt(k,d[k].iloc[low])} ({period(d,low,monthly)})."]
    if k=="u_rate": notes[0]=notes[0].replace("Unemployment rate","The unemployment rate")
    if k=="p_rate": notes[0]=notes[0].replace("Participation rate","The participation rate")
    if k=="inflation_rate": notes[0]=notes[0].replace("Inflation rate","The inflation rate")
    foot=f"Source: {source}  ·  {period(d,0,monthly)} – {period(d,-1,monthly)}"
    if not count:
        foot+="  ·  pp = percentage points"
    rec_colors = {
        "u_rate": "var(--teal)",
        "p_rate": "var(--purple)",
        "lf_employed": "var(--blue)",
        "lf_unemployed": "var(--coral)",
        "inflation_rate": "var(--purple)",
        "gdp_growth": "var(--teal)"
    }

    rec_style = {
        "--rec-color": rec_colors[k]
    }

    return (
        fig,
        LABELS[k],
        [html.Li(t) for t in notes],
        ADVICE[k],
        foot,
        rec_style
    )
