import dash
from dash import Dash, Input, Output, State, dcc, html

app = Dash(__name__, use_pages=True, title="HR Analytics")


# The menu updates when a teammate adds a registered Dash page.
def make_menu(path):
    menu_items = [
        ("Overview", "/"),
        ("Employee Attrition Analysis", "/module-1"),
        ("Attrition Risk Prediction", "/module-2"),
        ("Retention Budget Optimisation", "/module-3"),
        ("Labour Market", "/labour-market")
    ]

    pages = {page["path"]: page for page in dash.page_registry.values()}
    links = []

    for name, url in menu_items:
        if url in pages:
            href = pages[url]["relative_path"]
            style = "nav-link active" if path == href else "nav-link"
            links.append(dcc.Link(name, href=href, className=style))
        else:
            links.append(html.Span(
                name,
                className="nav-link",
                title="Page coming soon"
            ))

    return links


app.layout = html.Div([
    dcc.Location(id="current-url", refresh=False),
    dcc.Store(id="app-theme", storage_type="local", data="light"),

    html.Header(
        html.Div([
            dcc.Link([
                html.Span("HR", className="brand-icon"),
                html.Span("HR Analytics")
            ], href="/", className="brand"),

            html.Nav(id="main-menu", className="main-menu"),
            html.Button("🌙 Dark", id="theme-toggle", n_clicks=0,
                        className="theme-toggle", title="Switch to dark mode",
                        **{"aria-label": "Switch to dark mode"})
        ], className="nav-inner"),
        className="topbar"
    ),

    dash.page_container
])


@app.callback(Output("main-menu", "children"), Input("current-url", "pathname"))
def update_menu(path):
    return make_menu(path)


# Persist the chosen theme in this browser. No database writes.
app.clientside_callback(
    """function(n, current) {
        if (!n) return window.dash_clientside.no_update;
        return current === 'dark' ? 'light' : 'dark';
    }""",
    Output("app-theme", "data"), Input("theme-toggle", "n_clicks"),
    State("app-theme", "data"), prevent_initial_call=True
)

app.clientside_callback(
    """function(theme) {
        const dark = theme === 'dark';
        document.documentElement.dataset.theme = dark ? 'dark' : 'light';
        const label = dark ? 'Switch to light mode' : 'Switch to dark mode';
        return [dark ? '☀️ Light' : '🌙 Dark', label, label];
    }""",
    Output("theme-toggle", "children"), Output("theme-toggle", "title"),
    Output("theme-toggle", "aria-label"), Input("app-theme", "data")
)

if __name__ == "__main__":
    app.run(debug=False)