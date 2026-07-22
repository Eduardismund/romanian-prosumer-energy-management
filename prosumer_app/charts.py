"""Plotly chart builders and the clock-tick metric HTML."""
from __future__ import annotations

import numpy as np
import plotly.graph_objects as go

from config import (APP_COLOURS, APP_DISPLAY_NAMES, APPLIANCES, FONT_FAMILY,
                    GANTT_MARGIN_LEFT, GANTT_MARGIN_RIGHT)


def circle_metric_html(icon_name, label_text, value_text, rgb, intensity,
                       selected=False):
    intensity = max(0.0, min(intensity, 1.0))
    r, g, b = rgb
    alpha = 0.35 + intensity * 0.65
    icon_color = f"rgba({r}, {g}, {b}, {alpha:.3f})"
    selected_style = (
        f" background:rgba({r}, {g}, {b}, 0.10);"
        f" border:2px solid rgba({r}, {g}, {b}, 0.75);"
        f" border-radius:14px;" if selected else ""
    )
    return (
        f"<div style='display:flex; flex-direction:column;"
        f" align-items:center; justify-content:center; text-align:center;"
        f" padding:14px 6px; min-height:170px;{selected_style}'>"
        f"<div style='font-family:\"Material Symbols Outlined\";"
        f" font-size:64px; color:{icon_color}; line-height:1;"
        f" font-feature-settings:\"liga\";'>{icon_name}</div>"
        f"<div style='font-size:12px; color:#555; margin-top:8px;"
        f" letter-spacing:0.5px; font-weight:600;'>{label_text}</div>"
        f"<div style='font-size:26px; font-weight:700; margin-top:2px;"
        f" line-height:1.1; color:#1a1a1a;'>{value_text}</div>"
        f"</div>"
    )


def plot_forecasts(solar, cons, hours, cursor_h=None,
                   truth_solar=None, truth_cons=None):
    hours_ext = np.arange(25)
    solar_ext = np.concatenate([solar, solar[-1:]])
    cons_ext = np.concatenate([cons, cons[-1:]])
    fig = go.Figure()
    fig.add_trace(go.Scatter(
        x=hours_ext, y=solar_ext,
        fill="tozeroy",
        fillcolor="rgba(255, 200, 0, 0.30)",
        line=dict(color="#e6ac00", width=2.5),
        name="Solar forecast",
        hovertemplate="<b>Solar forecast</b><br>Hour %{x}<br>%{y:.2f} kW<extra></extra>",
    ))
    fig.add_trace(go.Scatter(
        x=hours_ext, y=cons_ext,
        line=dict(color="#1f77b4", width=2.5),
        name="Consumption forecast",
        hovertemplate="<b>Consumption forecast</b><br>Hour %{x}<br>%{y:.3f} kWh<extra></extra>",
    ))
    if truth_solar is not None:
        truth_solar_ext = np.concatenate([truth_solar, truth_solar[-1:]])
        fig.add_trace(go.Scatter(
            x=hours_ext, y=truth_solar_ext,
            mode="lines+markers",
            line=dict(color="#d35400", width=3, dash="dash"),
            marker=dict(color="#d35400", size=7, symbol="circle",
                        line=dict(color="#fff", width=1)),
            name="Solar actual",
            hovertemplate="<b>Solar actual</b><br>Hour %{x}<br>%{y:.2f} kW<extra></extra>",
        ))
    if truth_cons is not None:
        truth_cons_ext = np.concatenate([truth_cons, truth_cons[-1:]])
        fig.add_trace(go.Scatter(
            x=hours_ext, y=truth_cons_ext,
            mode="lines+markers",
            line=dict(color="#8e44ad", width=3, dash="dash"),
            marker=dict(color="#8e44ad", size=7, symbol="diamond",
                        line=dict(color="#fff", width=1)),
            name="Consumption actual",
            hovertemplate="<b>Consumption actual</b><br>Hour %{x}<br>%{y:.3f} kWh<extra></extra>",
        ))
    fig.update_layout(
        height=360,
        margin=dict(l=GANTT_MARGIN_LEFT, r=GANTT_MARGIN_RIGHT, t=30, b=50),
        xaxis=dict(
            title="Hour of day",
            tickmode="linear", tick0=0, dtick=2,
            range=[0, 24],
            gridcolor="#f0f0f0",
            zeroline=False,
            fixedrange=True,
        ),
        yaxis=dict(title="kW / kWh", gridcolor="#f0f0f0", zeroline=False,
                   fixedrange=True),
        legend=dict(
            orientation="h",
            yanchor="bottom", y=1.02,
            xanchor="left", x=0,
            bgcolor="rgba(0,0,0,0)",
        ),
        hovermode="x unified",
        plot_bgcolor="rgba(0,0,0,0)",
        paper_bgcolor="rgba(0,0,0,0)",
        font=dict(family=FONT_FAMILY, size=12, color="#222"),
        dragmode=False,
    )
    if cursor_h is not None:
        fig.add_vline(x=float(cursor_h),
                      line=dict(color="rgba(33, 33, 33, 0.55)", width=2,
                                dash="dash"))
    return fig


def plot_source_mix(solar_used, grid_bought, solar_exported):
    total = float(solar_used.sum() + grid_bought.sum() + solar_exported.sum())
    if total < 1e-6:
        total = 1.0
    parts = [
        ("Solar used at home", float(solar_used.sum()), "#27ae60"),
        ("Grid imported", float(grid_bought.sum()), "#c0392b"),
        ("Solar sold back", float(solar_exported.sum()), "#e6ac00"),
    ]
    fig = go.Figure()
    for label, value, color in parts:
        pct = value / total * 100
        fig.add_trace(go.Bar(
            x=[value], y=["Today"], orientation="h",
            marker=dict(color=color, line=dict(color="rgba(0,0,0,0.2)", width=1)),
            name=label,
            text=[f"{label}<br>{value:.1f} kWh · {pct:.0f}%"] if pct > 8 else "",
            textposition="inside",
            insidetextanchor="middle",
            textfont=dict(color="white", size=11, family=FONT_FAMILY),
            hovertemplate=f"<b>{label}</b><br>{value:.2f} kWh<br>{pct:.1f}% of the day<extra></extra>",
        ))
    fig.update_layout(
        barmode="stack",
        height=110,
        margin=dict(l=GANTT_MARGIN_LEFT, r=GANTT_MARGIN_RIGHT, t=10, b=10),
        xaxis=dict(visible=False, fixedrange=True, range=[0, total],
                   constrain="domain", automargin=False),
        yaxis=dict(visible=False, fixedrange=True, automargin=False),
        showlegend=False,
        plot_bgcolor="rgba(0,0,0,0)",
        paper_bgcolor="rgba(0,0,0,0)",
        font=dict(family=FONT_FAMILY, size=11),
        dragmode=False,
        bargap=0,
        clickmode="event+select",
    )
    return fig


def plot_compare_gantt(solar, cons, ppo_sched, user_sched, ppo_cost, user_cost,
                       cursor_h=None, highlight=None, cursor_metric=None):
    """Schedule chart; `highlight` spotlights one source-mix region and dims the rest."""
    names = list(APPLIANCES.keys())
    display_names = [APP_DISPLAY_NAMES[n] for n in names]

    delta = user_cost - ppo_cost

    fig = go.Figure()

    hours = np.arange(25)
    solar_ext = np.concatenate([solar, solar[-1:]])
    cons_ext = np.concatenate([cons, cons[-1:]])

    dim_factor = 0.30 if highlight is not None else 1.0
    solar_fill_color = f"rgba(255, 200, 0, {0.30 * dim_factor:.3f})"
    solar_line_color = f"rgba(230, 172, 0, {1.0 * dim_factor:.3f})"
    baseline_line_color = f"rgba(31, 119, 180, {1.0 * dim_factor:.3f})"
    total_line_color = f"rgba(11, 37, 69, {1.0 * dim_factor:.3f})"

    fig.add_trace(go.Scatter(
        x=hours, y=solar_ext,
        fill="tozeroy",
        fillcolor=solar_fill_color,
        line=dict(color=solar_line_color, width=2.5),
        name="Solar (kW)",
        hovertemplate="<b>Solar</b><br>Hour %{x}<br>%{y:.2f} kW<extra></extra>",
    ))

    n_fine = 24 * 60 + 1
    x_fine = np.linspace(0, 24, n_fine)
    h_floor = np.minimum(x_fine.astype(int), 23)
    baseline_fine = np.interp(x_fine, hours, cons_ext)
    solar_fine = np.interp(x_fine, hours, solar_ext)

    masks = {}
    for i, name in enumerate(names):
        s = int(user_sched[i])
        d = APPLIANCES[name]["duration"]
        masks[i] = (h_floor >= s) & (h_floor < s + d)

    stack_fine = baseline_fine.copy()
    order = sorted(range(len(names)), key=lambda i: int(user_sched[i]))
    for i in order:
        name = names[i]
        s = int(user_sched[i])
        d = APPLIANCES[name]["duration"]
        p = APPLIANCES[name]["power"]
        display = display_names[i]
        mask = masks[i]

        band_idx = np.where((x_fine >= s) & (x_fine <= s + d))[0]
        x_band = x_fine[band_idx]
        y_bottom = stack_fine[band_idx]
        y_top = y_bottom + np.where(mask[band_idx], p, 0.0)

        fig.add_trace(go.Scatter(
            x=x_band, y=y_bottom,
            mode="lines",
            line=dict(color="rgba(0,0,0,0)", width=0),
            hoverinfo="skip",
            showlegend=False,
        ))
        hex_color = APP_COLOURS[name].lstrip("#")
        br = int(hex_color[0:2], 16)
        bg = int(hex_color[2:4], 16)
        bb = int(hex_color[4:6], 16)
        band_alpha = 0.82 * dim_factor
        band_fill = f"rgba({br}, {bg}, {bb}, {band_alpha:.3f})"

        fig.add_trace(go.Scatter(
            x=x_band, y=y_top,
            mode="lines",
            line=dict(color=f"rgba(0,0,0,{0.45 * dim_factor:.3f})", width=1),
            fill="tonexty",
            fillcolor=band_fill,
            hovertemplate=(
                f"<b>{display}</b><br>"
                f"Runs h{s}:00 → h{s + d}:00<br>"
                f"+{p} kW above baseline<extra></extra>"
            ),
            showlegend=False,
            name=display,
        ))

        stack_fine[mask] += p

    total_load_fine = stack_fine

    import_top_fine = np.maximum(total_load_fine, solar_fine)
    grid_fill = ("rgba(120, 18, 18, 0.62)" if highlight == "grid_imported"
                 else "rgba(80, 10, 10, 0.45)")
    grid_line = ("rgba(140, 25, 25, 1.0)" if highlight == "grid_imported"
                 else "rgba(140, 25, 25, 0.95)")
    grid_line_w = 2.2 if highlight == "grid_imported" else 1.5
    fig.add_trace(go.Scatter(
        x=x_fine, y=solar_fine,
        mode="lines",
        line=dict(color="rgba(0,0,0,0)", width=0),
        hoverinfo="skip",
        showlegend=False,
    ))
    fig.add_trace(go.Scatter(
        x=x_fine, y=import_top_fine,
        mode="lines",
        line=dict(color=grid_line, width=grid_line_w),
        fill="tonexty",
        fillcolor=grid_fill,
        hoverinfo="skip",
        showlegend=False,
        name="Bought from grid",
    ))

    if highlight == "solar_used":
        self_consumed = np.minimum(solar_fine, total_load_fine)
        fig.add_trace(go.Scatter(
            x=x_fine, y=self_consumed,
            fill="tozeroy",
            fillcolor="rgba(39, 174, 96, 0.50)",
            line=dict(color="rgba(15, 110, 60, 0.95)", width=1.8),
            hoverinfo="skip",
            showlegend=False,
            name="Solar used at home",
        ))
    elif highlight == "solar_exported":
        export_top_fine = np.maximum(solar_fine, total_load_fine)
        fig.add_trace(go.Scatter(
            x=x_fine, y=total_load_fine,
            line=dict(color="rgba(0,0,0,0)", width=0),
            hoverinfo="skip",
            showlegend=False,
        ))
        fig.add_trace(go.Scatter(
            x=x_fine, y=export_top_fine,
            fill="tonexty",
            fillcolor="rgba(230, 172, 0, 0.60)",
            line=dict(color="rgba(160, 110, 0, 1.0)", width=1.8),
            hoverinfo="skip",
            showlegend=False,
            name="Solar sold back",
        ))

    fig.add_trace(go.Scatter(
        x=hours, y=cons_ext,
        line=dict(color=baseline_line_color, width=2.5),
        name="Baseline",
        hovertemplate="<b>Baseline</b><br>Hour %{x}<br>%{y:.3f} kW<extra></extra>",
    ))

    fig.add_trace(go.Scatter(
        x=x_fine, y=total_load_fine,
        line=dict(color=total_line_color, width=2, dash="dot"),
        name="Total load",
        hovertemplate="<b>Total load</b><br>Hour %{x:.2f}<br>%{y:.2f} kW"
                      "<extra></extra>",
    ))

    fig.add_trace(go.Scatter(
        x=hours, y=solar_ext,
        mode="lines",
        line=dict(color=solar_line_color, width=2.5),
        showlegend=False,
        hoverinfo="skip",
        name="Solar (overlay)",
    ))

    fig.update_xaxes(title="Hour of day", range=[0, 24], dtick=2,
                     gridcolor="#f0f0f0", zeroline=False, fixedrange=True)
    fig.update_yaxes(title="kW",
                     gridcolor="#f0f0f0", zeroline=False, fixedrange=True,
                     automargin=False, rangemode="tozero")

    fig.update_layout(
        height=460,
        margin=dict(l=GANTT_MARGIN_LEFT, r=GANTT_MARGIN_RIGHT, t=4, b=40),
        showlegend=False,
        plot_bgcolor="rgba(0,0,0,0)",
        paper_bgcolor="rgba(0,0,0,0)",
        font=dict(family=FONT_FAMILY, size=12, color="#222"),
        dragmode=False,
        hovermode="x unified",
    )

    if cursor_h is not None:
        fig.add_vline(x=float(cursor_h),
                      line=dict(color="rgba(33, 33, 33, 0.55)", width=2,
                                dash="dash"))

        if cursor_metric and 0 <= int(cursor_h) <= 24:
            idx = min(int(cursor_h), 23)
            run = np.zeros(24, dtype=float)
            for j, n in enumerate(names):
                sj = int(user_sched[j])
                dj = APPLIANCES[n]["duration"]
                pj = APPLIANCES[n]["power"]
                for t in range(sj, sj + dj):
                    if 0 <= t < 24:
                        run[t] += pj
            sol_v = float(solar[idx])
            cons_v = float(cons[idx])
            app_v = float(run[idx])
            net_v = sol_v - (cons_v + app_v)
            if cursor_metric == "solar":
                y_value, label_text = sol_v, f"Solar · {sol_v:.2f} kW"
                rgb = (240, 170, 25)
            elif cursor_metric == "baseline":
                y_value, label_text = cons_v, f"Baseline · {cons_v:.3f} kW"
                rgb = (31, 119, 180)
            elif cursor_metric == "appliances":
                y_value = cons_v + app_v
                label_text = f"Appliances · +{app_v:.1f} kW"
                rgb = (150, 100, 200)
            elif cursor_metric == "net":
                if net_v >= 0:
                    y_value = sol_v
                    label_text = f"Selling · {net_v:.2f} kW"
                    rgb = (39, 174, 96)
                else:
                    y_value = cons_v + app_v
                    label_text = f"Buying · {-net_v:.2f} kW"
                    rgb = (192, 57, 43)
            else:
                y_value = None
            if y_value is not None:
                r, g, b = rgb
                fig.add_vrect(
                    x0=float(cursor_h) - 0.5,
                    x1=float(cursor_h) + 0.5,
                    fillcolor=f"rgba({r}, {g}, {b}, 0.22)",
                    line=dict(width=0),
                    layer="above",
                )
                fig.add_annotation(
                    x=float(cursor_h), y=y_value,
                    text=f"<b>{label_text}</b>",
                    showarrow=True,
                    arrowhead=2, arrowwidth=2,
                    arrowcolor=f"rgb({r}, {g}, {b})",
                    bgcolor=f"rgba({r}, {g}, {b}, 0.95)",
                    bordercolor=f"rgba({max(r-30,0)}, {max(g-30,0)},"
                                f" {max(b-30,0)}, 0.95)",
                    borderwidth=1,
                    font=dict(color="white", size=12, family=FONT_FAMILY),
                    ax=0, ay=-32,
                )
    return fig
