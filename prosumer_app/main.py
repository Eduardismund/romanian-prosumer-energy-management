"""Streamlit entry point."""
from __future__ import annotations

import random as pyrandom
from datetime import date, timedelta

import numpy as np
import streamlit as st
import streamlit.components.v1 as components

import styles
from charts import (circle_metric_html, plot_compare_gantt, plot_forecasts,
                    plot_source_mix)
from config import (APP_COLOURS, APP_ICONS_MD, APPLIANCES, CHART_CONFIG,
                    FONT_FAMILY, GANTT_MARGIN_LEFT, GANTT_MARGIN_RIGHT,
                    MAX_DATE, MIN_DATE, SLIDER_THUMB_RADIUS, TOPUP_AMOUNT)
from forecasting import forecast_for_date
from resources import load_data, load_models
from scheduling import (compute_flows, ppo_schedule, random_cost_avg,
                        self_sufficiency_pct, simulate_day)

st.set_page_config(page_title="HEMS Demo", page_icon="⚡",
                   layout="wide", initial_sidebar_state="expanded")

st.markdown(styles.MATERIAL_SYMBOLS_LINK, unsafe_allow_html=True)
st.markdown(styles.CHROME_CSS, unsafe_allow_html=True)
st.markdown(styles.appliance_theme_css(), unsafe_allow_html=True)
st.markdown(styles.METRIC_CSS, unsafe_allow_html=True)

st.title(":material/bolt: Romanian Prosumer Energy Scheduler")

solar_model, cons_model, ppo_model, solar_scaler, cons_scaler = load_models()
df_solar, df_cons = load_data()

if "balance" not in st.session_state:
    st.session_state["balance"] = 500.0
if "committed_days" not in st.session_state:
    st.session_state["committed_days"] = {}


def _topup_balance():
    st.session_state["balance"] += TOPUP_AMOUNT


def _set_date(target):
    st.session_state["date_input"] = target


def _random_date():
    delta = (MAX_DATE - MIN_DATE).days
    st.session_state["date_input"] = MIN_DATE + timedelta(days=pyrandom.randint(0, delta))


with st.sidebar:
    pick_col, place_col = st.columns([3, 2], vertical_alignment="bottom")
    with pick_col:
        st.header(":material/calendar_today: Pick a day")
    with place_col:
        st.markdown(
            "<div style='text-align:right; padding-bottom:6px;"
            " color:#666; font-size:13px;'>"
            "<span style='font-family:\"Material Symbols Outlined\";"
            " font-size:16px; vertical-align:-3px;"
            " font-feature-settings:\"liga\";'>location_on</span>"
            " <b>Cluj-Napoca</b></div>",
            unsafe_allow_html=True,
        )
    selected = st.date_input("Date",
                             value=None,
                             min_value=MIN_DATE, max_value=MAX_DATE,
                             key="date_input")

    st.markdown("**Jump to a season:**")
    b1, b2 = st.columns(2)
    season_targets = [
        (b1, ":material/ac_unit: Winter",     date(2023, 1, 15)),
        (b2, ":material/local_florist: Spring", date(2023, 4, 15)),
        (b1, ":material/wb_sunny: Summer",    date(2023, 7, 15)),
        (b2, ":material/eco: Autumn",         date(2023, 10, 15)),
    ]
    for col, label, target in season_targets:
        with col:
            st.button(label, use_container_width=True,
                      on_click=_set_date, args=(target,))
    st.button(":material/casino: Random day", use_container_width=True,
              on_click=_random_date)


@st.cache_data(show_spinner=False)
def _cached_forecast(d, _df_solar, _df_cons, _solar_model, _cons_model,
                     _solar_scaler, _cons_scaler):
    return forecast_for_date(d, _df_solar, _df_cons, _solar_model,
                             _cons_model, _solar_scaler, _cons_scaler)


st.markdown(styles.WALLET_CSS, unsafe_allow_html=True)
with st.container(key="wallet_floating"):
    st.markdown(
        f"<div style='font-size:10px; color:#888; letter-spacing:1.5px;"
        f" text-transform:uppercase; font-weight:600;'>Wallet</div>"
        f"<div style='font-size:24px; font-weight:700; color:#2a9d8f;"
        f" font-family:{FONT_FAMILY}; line-height:1.05;'>"
        f"{st.session_state['balance']:.2f} RON</div>"
        f"<div style='font-size:10px; color:#666; margin-bottom: 4px;'>"
        f"{len(st.session_state['committed_days'])} day(s) scheduled"
        f"</div>",
        unsafe_allow_html=True,
    )
    st.button(
        f":material/add: {TOPUP_AMOUNT:.0f} RON",
        on_click=_topup_balance,
        use_container_width=False,
        key="wallet_topup_btn",
    )

if st.session_state.get("scroll_to_top"):
    st.session_state["scroll_to_top"] = False
    components.html(
        "<script>window.parent.scrollTo({top: 0, behavior: 'smooth'});"
        "</script>",
        height=0,
    )

if selected is None:
    st.info(
        "Pick a day from the left panel to see the forecasts and the "
        "recommended schedule. The Winter / Spring / Summer / Autumn "
        "buttons jump to one canonical day per season; **Random day** "
        "picks anything in 2023.",
        icon=":material/west:",
    )
    st.stop()

try:
    solar_fc, cons_fc, truth_solar, truth_cons, target_solar, target_cons = (
        _cached_forecast(selected, df_solar, df_cons,
                         solar_model, cons_model,
                         solar_scaler, cons_scaler)
    )
except ValueError as e:
    st.error(f"{e}")
    st.stop()


def _select_date(d):
    st.session_state["date_input"] = d


with st.container(border=True):
    st.markdown("##### :material/calendar_view_week: Next few days")
    strip_cols = st.columns(4)
    for i, col in enumerate(strip_cols):
        d_i = selected + timedelta(days=i)
        if d_i > MAX_DATE:
            with col:
                st.caption("-")
            continue
        try:
            s_i, _, _, _, _, _ = _cached_forecast(
                d_i, df_solar, df_cons, solar_model, cons_model,
                solar_scaler, cons_scaler)
            yield_kwh = float(s_i.sum())
            if yield_kwh > 22:
                icon = ":material/wb_sunny:"
            elif yield_kwh > 12:
                icon = ":material/partly_cloudy_day:"
            else:
                icon = ":material/rainy:"
            label = d_i.strftime("%a, %b %d")
            is_selected = (d_i == selected)
            with col:
                st.button(
                    f"{icon}\n\n**{label}**\n\n{yield_kwh:.0f} kWh",
                    key=f"day_tile_{d_i.isoformat()}",
                    on_click=_select_date,
                    args=(d_i,),
                    use_container_width=True,
                    type="primary" if is_selected else "secondary",
                )
        except ValueError:
            with col:
                st.caption("-")

with st.spinner("Optimising the day..."):
    ppo_sched = ppo_schedule(ppo_model, solar_fc, cons_fc)
    ppo_cost = simulate_day(solar_fc, cons_fc, ppo_sched)
    random_cost = random_cost_avg(solar_fc, cons_fc)

if "view_mode" not in st.session_state:
    st.session_state["view_mode"] = "forecast"


def _enter_plan_view():
    st.session_state["view_mode"] = "plan"
    key_suffix = selected.isoformat()
    for i, name in enumerate(APPLIANCES.keys()):
        st.session_state[f"manual_{name}_{key_suffix}"] = int(ppo_sched[i])


def _enter_forecast_view():
    st.session_state["view_mode"] = "forecast"


def render_clock_tick(solar_fc, cons_fc, user_starts, key_suffix,
                      show_appliances=True,
                      truth_solar=None, truth_cons=None):
    cursor_key = f"hour_cursor_{key_suffix}"
    cursor_h = int(st.session_state.get(cursor_key, 12))

    edge_pad_l = GANTT_MARGIN_LEFT - SLIDER_THUMB_RADIUS
    edge_pad_r = GANTT_MARGIN_RIGHT - SLIDER_THUMB_RADIUS

    st.markdown(
        f"""
        <style>
        .st-key-clock_tick_row [data-testid="stSlider"] {{
            padding-left:  {edge_pad_l}px;
            padding-right: {edge_pad_r}px;
        }}
        .st-key-clock_tick_row [data-testid="stSliderThumbValue"],
        .st-key-clock_tick_row [data-testid="stSliderTickBar"],
        .st-key-clock_tick_row [data-testid="stTickBarMin"],
        .st-key-clock_tick_row [data-testid="stTickBarMax"],
        .st-key-clock_tick_row [data-baseweb="slider"] [role="slider"] > div {{
            display: none !important;
        }}
        </style>
        """,
        unsafe_allow_html=True,
    )
    st.markdown(
        f"<div style='padding-left:{GANTT_MARGIN_LEFT}px; "
        f"padding-right:{GANTT_MARGIN_RIGHT}px;'>"
        f"<div style='text-align:center; margin: 6px 0 -8px 0; "
        f"font-size:46px; font-weight:700; color:#2a9d8f; "
        f"font-family:{FONT_FAMILY}; letter-spacing:2px; line-height:1.1;'>"
        f"{cursor_h:02d}:00</div></div>",
        unsafe_allow_html=True,
    )
    with st.container(key="clock_tick_row"):
        st.slider(
            "Hour of day",
            min_value=0, max_value=24, value=12,
            format="%02d:00",
            key=cursor_key,
            label_visibility="collapsed",
        )

    idx = min(cursor_h, 23)
    _, _, _, running_user = compute_flows(solar_fc, cons_fc, user_starts)
    sol_h = float(solar_fc[idx])
    cons_h = float(cons_fc[idx])
    app_h = float(running_user[idx])
    net = sol_h - (cons_h + app_h)

    sol_max = max(float(solar_fc.max()), 0.1)
    cons_max = max(float(cons_fc.max()), 0.05)
    app_max = sum(APPLIANCES[n]["power"] for n in APPLIANCES)
    net_max = 5.0

    cursor_metric_key = f"cursor_metric_{key_suffix}"
    cursor_metric = st.session_state.get(cursor_metric_key)

    st.markdown(styles.METRIC_BLOCK_OVERLAY_CSS, unsafe_allow_html=True)

    def _click_metric_block(col, name, icon, label, value_text, rgb,
                            intensity):
        with col, st.container(key=f"metric_block_{name}_{key_suffix}"):
            st.markdown(
                circle_metric_html(icon, label, value_text, rgb, intensity,
                                   selected=(cursor_metric == name)),
                unsafe_allow_html=True,
            )
            if st.button(
                " ",
                key=f"metric_btn_{name}_{key_suffix}",
            ):
                st.session_state[cursor_metric_key] = (
                    None if cursor_metric == name else name
                )
                st.rerun(scope="fragment")

    if show_appliances:
        hc = st.columns(4)
        _click_metric_block(hc[0], "solar", "wb_sunny", "Solar",
                            f"{sol_h:.2f} kW", (240, 170, 25),
                            sol_h / sol_max)
        _click_metric_block(hc[1], "baseline", "home", "Baseline",
                            f"{cons_h:.3f} kWh", (31, 119, 180),
                            cons_h / cons_max)
        _click_metric_block(hc[2], "appliances", "bolt", "Appliances",
                            f"{app_h:.1f} kW", (150, 100, 200),
                            app_h / app_max)
        if net >= 0:
            _click_metric_block(hc[3], "net", "savings", "Selling surplus",
                                f"{net:.2f} kW", (39, 174, 96),
                                net / net_max)
        else:
            _click_metric_block(hc[3], "net", "payments", "Buying from grid",
                                f"{-net:.2f} kW", (192, 57, 43),
                                -net / net_max)
    else:
        if truth_solar is not None and truth_cons is not None:
            ts_h = float(truth_solar[idx])
            tc_h = float(truth_cons[idx])
            sol_max_cmp = max(sol_max, float(truth_solar.max()), 0.1)
            cons_max_cmp = max(cons_max, float(truth_cons.max()), 0.05)
            hc = st.columns(4)
            _click_metric_block(hc[0], "solar", "wb_sunny",
                                "Solar (forecast)",
                                f"{sol_h:.2f} kW", (240, 170, 25),
                                sol_h / sol_max_cmp)
            _click_metric_block(hc[1], "solar_actual", "solar_power",
                                "Solar (actual)",
                                f"{ts_h:.2f} kW", (211, 84, 0),
                                ts_h / sol_max_cmp)
            _click_metric_block(hc[2], "baseline", "home",
                                "Baseline (forecast)",
                                f"{cons_h:.3f} kWh", (31, 119, 180),
                                cons_h / cons_max_cmp)
            _click_metric_block(hc[3], "baseline_actual", "electric_meter",
                                "Baseline (actual)",
                                f"{tc_h:.3f} kWh", (142, 68, 173),
                                tc_h / cons_max_cmp)
        else:
            _, c1, c2, _ = st.columns([1, 2, 2, 1])
            _click_metric_block(c1, "solar", "wb_sunny", "Solar",
                                f"{sol_h:.2f} kW", (240, 170, 25),
                                sol_h / sol_max)
            _click_metric_block(c2, "baseline", "home", "Baseline",
                                f"{cons_h:.3f} kWh", (31, 119, 180),
                                cons_h / cons_max)
    return cursor_h


def _reset_sliders_to_ppo(ppo_sched, key_suffix):
    for i, name in enumerate(APPLIANCES.keys()):
        st.session_state[f"manual_{name}_{key_suffix}"] = int(ppo_sched[i])


def _render_appliance_sliders(ppo_sched, key_suffix):
    committed = key_suffix in st.session_state["committed_days"]
    user_starts = []
    for i, name in enumerate(APPLIANCES.keys()):
        max_start = APPLIANCES[name]["deadline"] - APPLIANCES[name]["duration"]
        slider_key = f"manual_{name}_{key_suffix}"
        color = APP_COLOURS[name]
        d = APPLIANCES[name]["duration"]
        p = APPLIANCES[name]["power"]
        ppo_h = int(ppo_sched[i])
        current_h = int(st.session_state.get(slider_key, ppo_h))
        fill_pct = (current_h / max_start * 100) if max_start > 0 else 0
        ppo_pct = (ppo_h / max_start * 100) if max_start > 0 else 0

        st.markdown(
            f"""
            <style>
            .st-key-app_slider_{name} [data-baseweb="slider"]::before {{
                background: linear-gradient(to right,
                    {color} 0%, {color} {fill_pct}%,
                    #d8dde2 {fill_pct}%, #d8dde2 100%) !important;
            }}
            .st-key-app_slider_{name} [data-baseweb="slider"]::after {{
                content: "";
                position: absolute;
                left: {ppo_pct}%;
                top: 50%;
                transform: translate(-50%, -50%);
                width: 5px; height: 26px;
                background:
                    linear-gradient(135deg, rgba(255,255,255,0.22) 0%,
                                              rgba(255,255,255,0.04) 45%,
                                              transparent 60%),
                    linear-gradient(to bottom, #1a2536 0%, #2c3e50 55%,
                                                 #3d556d 100%);
                border-radius: 3px;
                box-shadow:
                    0 0 0 2px white,
                    0 1px 2px rgba(0, 0, 0, 0.45),
                    0 3px 6px rgba(0, 0, 0, 0.18);
                z-index: 3; pointer-events: none;
            }}
            </style>
            """,
            unsafe_allow_html=True,
        )

        icon_name = (APP_ICONS_MD[name]
                     .removeprefix(":material/").removesuffix(":"))

        with st.container(key=f"app_row_{name}"):
            icon_col, body_col = st.columns(
                [1, 3], vertical_alignment="center", gap="xxsmall")
            with icon_col:
                st.markdown(
                    f"<div style='font-family: \"Material Symbols Outlined\";"
                    f" font-size: 56px; color: {color}; line-height: 1;"
                    f" text-align: right; padding-right: 8px;"
                    f" font-feature-settings: \"liga\";'>"
                    f"{icon_name}</div>",
                    unsafe_allow_html=True,
                )
            with body_col, st.container(key=f"app_slider_{name}"):
                h = st.slider(
                    name.replace("_", " ").title(),
                    min_value=0,
                    max_value=max_start,
                    value=ppo_h,
                    key=slider_key,
                    disabled=committed,
                )
                user_starts.append(h)

    st.button(
        ":material/add: Add appliance",
        use_container_width=True,
        key="add_appliance_placeholder",
        disabled=True,
    )
    return user_starts


with st.sidebar:
    if st.session_state["view_mode"] == "forecast":
        st.markdown("**Compare forecast to reality**")
        st.toggle(
            "Show actual day on the chart",
            key=f"show_truth_{selected.isoformat()}",
        )
    else:
        st.markdown("**Adjust your schedule**")
        _render_appliance_sliders(ppo_sched, selected.isoformat())


@st.fragment
def _what_if_section(solar_fc, cons_fc, ppo_sched, ppo_cost,
                     random_cost, key_suffix):
    if True:
        user_starts = [
            int(st.session_state.get(
                f"manual_{name}_{key_suffix}", int(ppo_sched[i])))
            for i, name in enumerate(APPLIANCES.keys())
        ]
        user_cost = simulate_day(solar_fc, cons_fc, user_starts)

        solar_used, grid_bought, solar_exported, _ = compute_flows(
            solar_fc, cons_fc, user_starts)
        total_load_arr = cons_fc.astype(float).copy()
        for j, n in enumerate(APPLIANCES.keys()):
            sj = int(user_starts[j])
            dj = APPLIANCES[n]["duration"]
            for t in range(sj, sj + dj):
                total_load_arr[t] += APPLIANCES[n]["power"]
        ss_pct = self_sufficiency_pct(solar_used, total_load_arr)

        cursor_key = f"hour_cursor_{key_suffix}"
        cursor_h = int(st.session_state.get(cursor_key, 12))

        sourcemix_key = f"source_mix_{key_suffix}"
        sourcemix_event = st.session_state.get(sourcemix_key)
        highlight = None
        if (sourcemix_event
                and getattr(sourcemix_event, "selection", None)):
            sel = sourcemix_event.selection
            pts = (sel.get("points", []) if isinstance(sel, dict)
                   else getattr(sel, "points", []))
            if pts:
                p = pts[0]
                curve_idx = (p.get("curve_number") if isinstance(p, dict)
                             else getattr(p, "curve_number", 0))
                if curve_idx is None:
                    curve_idx = 0
                highlight = ["solar_used", "grid_imported",
                             "solar_exported"][int(curve_idx)]

        cursor_metric_pin = st.session_state.get(
            f"cursor_metric_{key_suffix}")
        st.plotly_chart(
            plot_compare_gantt(solar_fc, cons_fc,
                               ppo_sched, user_starts,
                               ppo_cost, user_cost,
                               cursor_h=cursor_h,
                               highlight=highlight,
                               cursor_metric=cursor_metric_pin),
            use_container_width=True, config=CHART_CONFIG,
        )

        render_clock_tick(solar_fc, cons_fc, user_starts, key_suffix)
        st.markdown(
            "<div style='text-align: center; font-weight: 600; "
            "margin: 6px 0 4px 0;'>Where today's energy goes: "
            "<span style='color:#888; font-weight:400;'>"
            "click a segment to spotlight it on the schedule above"
            "</span></div>",
            unsafe_allow_html=True,
        )
        st.plotly_chart(
            plot_source_mix(solar_used, grid_bought, solar_exported),
            use_container_width=True, config=CHART_CONFIG,
            on_select="rerun",
            selection_mode=("points",),
            key=sourcemix_key,
        )

        st.divider()
        committed_info = st.session_state["committed_days"].get(key_suffix)
        if committed_info is None:
            ss_metric_col, pay_metric_col, commit_btn_col = st.columns(
                [1, 1.4, 1.2], vertical_alignment="center")
            with ss_metric_col:
                st.metric(
                    ":material/solar_power: Self-sufficiency",
                    f"{ss_pct:.0f}%",
                )
            with pay_metric_col:
                matches_ppo = all(
                    int(user_starts[i]) == int(ppo_sched[i])
                    for i in range(len(ppo_sched))
                )
                value_color = "#1f8a3a" if matches_ppo else "#c62828"
                st.markdown(
                    f"<div style='text-align:center;'>"
                    f"<div style='font-size:14px; color:#555;"
                    f" letter-spacing:0.3px; font-weight:600;'>"
                    f"<span style='font-family:\"Material Symbols Outlined\";"
                    f" font-size:18px; vertical-align:-3px;"
                    f" font-feature-settings:\"liga\";'>payments</span>"
                    f" You pay today</div>"
                    f"<div style='font-size:30px; font-weight:700;"
                    f" color:{value_color}; line-height:1.2;'>"
                    f"{user_cost:.2f} RON</div>"
                    f"</div>",
                    unsafe_allow_html=True,
                )
            with commit_btn_col:
                if st.button(
                    ":material/check_circle: Set schedule",
                    type="primary",
                    use_container_width=True,
                    key=f"commit_{key_suffix}",
                ):
                    st.session_state["committed_days"][key_suffix] = {
                        "cost": user_cost,
                        "starts": list(user_starts),
                    }
                    st.session_state["balance"] -= user_cost
                    st.rerun()
        else:
            done_col, next_col = st.columns([3, 1])
            with done_col:
                st.success(
                    f"Schedule set for {key_suffix}. "
                    f"{committed_info['cost']:.2f} RON debited.",
                    icon=":material/check_circle:",
                )
            with next_col:
                cur_day = date.fromisoformat(key_suffix)
                next_day = cur_day + timedelta(days=1)
                if next_day <= MAX_DATE:
                    if st.button(
                        ":material/east: Next day",
                        type="primary",
                        use_container_width=True,
                        key=f"next_{key_suffix}",
                    ):
                        st.session_state["date_input"] = next_day
                        st.session_state["scroll_to_top"] = True
                        st.rerun()
                else:
                    st.caption("End of 2023")


with st.container(border=True):
    title_col, toggle_col = st.columns([5, 1.2], vertical_alignment="center")
    with title_col:
        if st.session_state["view_mode"] == "forecast":
            st.subheader(
                f"Forecast for {selected.strftime('%A, %B %d, %Y')}"
            )
        else:
            st.subheader(f"Plan for {selected.strftime('%A, %B %d, %Y')}")
    with toggle_col:
        if st.session_state["view_mode"] == "forecast":
            st.button(
                ":material/event_note: Plan day",
                use_container_width=True,
                on_click=_enter_plan_view,
            )
        else:
            st.button(
                ":material/show_chart: Forecast",
                use_container_width=True,
                on_click=_enter_forecast_view,
            )

    if st.session_state["view_mode"] == "forecast":
        forecast_key_suffix = selected.isoformat()
        cursor_key = f"hour_cursor_{forecast_key_suffix}"
        cursor_h = int(st.session_state.get(cursor_key, 12))
        hours = np.arange(24)
        show_truth = bool(
            st.session_state.get(f"show_truth_{forecast_key_suffix}", False)
        )
        st.plotly_chart(
            plot_forecasts(solar_fc, cons_fc, hours, cursor_h=cursor_h,
                           truth_solar=truth_solar if show_truth else None,
                           truth_cons=truth_cons if show_truth else None),
            use_container_width=True, config=CHART_CONFIG,
        )
        render_clock_tick(solar_fc, cons_fc, list(ppo_sched),
                          forecast_key_suffix, show_appliances=False,
                          truth_solar=truth_solar if show_truth else None,
                          truth_cons=truth_cons if show_truth else None)
    else:
        _what_if_section(solar_fc, cons_fc, ppo_sched, ppo_cost,
                         random_cost,
                         key_suffix=selected.isoformat())
