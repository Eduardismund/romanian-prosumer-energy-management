"""Model and dataset loading, cached once per session."""
from __future__ import annotations

import pickle

import numpy as np
import pandas as pd
import streamlit as st
from tensorflow import keras

from compat import PPO
from config import ROOT


@st.cache_resource(show_spinner="Loading models...")
def load_models():
    solar = keras.models.load_model(ROOT / "models" / "lstm_solar_final.keras")
    cons = keras.models.load_model(ROOT / "models" / "lstm_consumption_baseline_final.keras")
    ppo = PPO.load(str(ROOT / "models" / "ppo_scheduler_oneshot_v2_final"))
    with open(ROOT / "models" / "scaler_solar_final.pkl", "rb") as f:
        solar_scaler = pickle.load(f)
    with open(ROOT / "models" / "scaler_consumption_baseline.pkl", "rb") as f:
        cons_scaler = pickle.load(f)
    return solar, cons, ppo, solar_scaler, cons_scaler


@st.cache_resource(show_spinner="Loading datasets...")
def load_data():
    df_solar = pd.read_csv(ROOT / "data" / "solar_processed.csv",
                           index_col=0, parse_dates=True)

    df_cons = pd.read_excel(ROOT / "data" / "consumption_romania.xlsx",
                            sheet_name="Electrical energy consumption",
                            parse_dates=False)
    df_cons = df_cons[df_cons["Date"].notna()]
    df_cons["datetime"] = pd.to_datetime(df_cons["Date"], errors="coerce")
    df_cons = df_cons[df_cons["datetime"].notna()].set_index("datetime").sort_index()

    WASHER_SIG, DISHW_SIG, BASELOAD = 1947.205674, 1654.372340, 56.5
    washer_h = np.isclose(df_cons["Appliances & Devices [Wh]"], WASHER_SIG)
    dishw_h = np.isclose(df_cons["Appliances & Devices [Wh]"], DISHW_SIG)
    for c in ["Appliances & Devices [Wh]", "Lighting [Wh]", "DHW [Wh]"]:
        df_cons[c] = df_cons[c].astype(float).fillna(0).clip(lower=0)
    df_cons["appliances_clean_wh"] = df_cons["Appliances & Devices [Wh]"].copy()
    df_cons.loc[washer_h, "appliances_clean_wh"] -= (WASHER_SIG - BASELOAD)
    df_cons.loc[dishw_h, "appliances_clean_wh"] -= (DISHW_SIG - BASELOAD)
    df_cons["appliances_clean_wh"] = df_cons["appliances_clean_wh"].clip(lower=0)
    df_cons["baseline_total_wh"] = (
        df_cons["appliances_clean_wh"]
        + df_cons["Lighting [Wh]"]
        + df_cons["DHW [Wh]"]
    ).clip(lower=0)
    df_cons["consumption"] = df_cons["baseline_total_wh"] / 1000
    df_cons["hour"] = df_cons.index.hour
    df_cons["day_of_week"] = df_cons.index.dayofweek
    df_cons["month"] = df_cons.index.month
    df_cons["is_weekend"] = (df_cons["day_of_week"] >= 5).astype(int)
    df_cons["consumption_lag_24h"] = df_cons["consumption"].shift(24)
    df_cons["consumption_rolling_24h"] = df_cons["consumption"].rolling(24).mean()
    df_cons = df_cons.dropna()

    return df_solar, df_cons
