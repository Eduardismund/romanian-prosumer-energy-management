"""Shared constants and runtime configuration."""
from __future__ import annotations

from datetime import date
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent

APPLIANCES = {
    "washing_machine": {"power": 2.0, "duration": 2, "deadline": 20},
    "dishwasher":      {"power": 1.8, "duration": 2, "deadline": 22},
    "ev_charger":      {"power": 3.5, "duration": 4, "deadline": 24},
}
APP_COLOURS = {
    "washing_machine": "#d62728",
    "dishwasher":      "#9467bd",
    "ev_charger":      "#2ca02c",
}
APP_ICONS_MD = {
    "washing_machine": ":material/local_laundry_service:",
    "dishwasher":      ":material/dishwasher_gen:",
    "ev_charger":      ":material/electric_car:",
}
APP_DISPLAY_NAMES = {
    "washing_machine": "Washing machine",
    "dishwasher":      "Dishwasher",
    "ev_charger":      "EV charger",
}

PRICE_BUY = 0.88
PRICE_SELL = 0.15
HORIZON = 24
SOLAR_SCALE = 5.0
CONS_SCALE = 2.0
SOLAR_FEATURES = ["P", "H_sun", "T2m", "WS10m", "hour", "month"]
CONS_FEATURES = ["consumption", "hour", "day_of_week", "month", "is_weekend",
                 "consumption_lag_24h", "consumption_rolling_24h"]
CONS_TRAIN_BOUNDARY_DOY = 292

FONT_FAMILY = "Inter, system-ui, -apple-system, BlinkMacSystemFont, sans-serif"

GANTT_MARGIN_LEFT = 60
GANTT_MARGIN_RIGHT = 60
SLIDER_THUMB_RADIUS = 9

CHART_CONFIG = {
    "displayModeBar": False,
    "displaylogo": False,
    "scrollZoom": False,
    "doubleClick": False,
    "staticPlot": False,
}

MIN_DATE = date(2023, 1, 8)
MAX_DATE = date(2023, 12, 24)
TOPUP_AMOUNT = 100.0
