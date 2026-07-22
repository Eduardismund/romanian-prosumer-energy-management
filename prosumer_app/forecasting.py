"""Day-ahead solar and consumption forecast assembly."""
from __future__ import annotations

import numpy as np
import pandas as pd

from config import CONS_FEATURES, HORIZON, SOLAR_FEATURES


def forecast_for_date(d, df_solar, df_cons, solar_model, cons_model,
                      solar_scaler, cons_scaler):
    """24h solar/consumption forecasts for day d, with the matching truth arrays."""
    cons_year = df_cons.index[0].year
    target_solar_date = pd.Timestamp(d.year, d.month, d.day)
    target_cons_date = pd.Timestamp(cons_year, d.month, d.day)

    solar_mask = df_solar.index.normalize() == target_solar_date
    if not solar_mask.any():
        raise ValueError(f"Solar data unavailable for {target_solar_date.date()}")
    cons_mask = df_cons.index.normalize() == target_cons_date
    if not cons_mask.any():
        raise ValueError(f"Consumption data unavailable for {target_cons_date.date()}")

    s_end = int(solar_mask.argmax())
    c_end = int(cons_mask.argmax())
    target_solar = df_solar.index[s_end]
    target_cons = df_cons.index[c_end]

    if s_end < 168 or s_end + HORIZON > len(df_solar):
        raise ValueError("Solar window out of range for this date")
    if c_end < 168 or c_end + HORIZON > len(df_cons):
        raise ValueError("Consumption window out of range for this date")

    solar_input = df_solar.iloc[s_end - 168:s_end][SOLAR_FEATURES].values
    cons_input = df_cons.iloc[c_end - 168:c_end][CONS_FEATURES].values

    solar_scaled = solar_scaler.transform(solar_input).reshape(1, 168, len(SOLAR_FEATURES))
    cons_scaled = cons_scaler.transform(cons_input).reshape(1, 168, len(CONS_FEATURES))

    solar_pred = solar_model.predict(solar_scaled, verbose=0)
    cons_pred = cons_model.predict(cons_scaled, verbose=0)

    def denorm(pred, scaler, n_features):
        dummy = np.zeros((HORIZON, n_features))
        dummy[:, 0] = pred[0]
        return scaler.inverse_transform(dummy)[:, 0]

    solar_W = denorm(solar_pred, solar_scaler, len(SOLAR_FEATURES))
    cons_kWh = denorm(cons_pred, cons_scaler, len(CONS_FEATURES))

    solar_kW = (solar_W / 1000) * 20 * 0.2
    solar_kW = np.maximum(solar_kW, 0.0)
    cons_kWh = np.maximum(cons_kWh, 0.0)

    truth_solar_W = df_solar.iloc[s_end:s_end + HORIZON]["P"].values
    truth_solar_kW = np.maximum((truth_solar_W / 1000) * 20 * 0.2, 0.0)
    truth_cons_kWh = np.maximum(df_cons.iloc[c_end:c_end + HORIZON]["consumption"].values, 0.0)

    return (solar_kW.astype(np.float32), cons_kWh.astype(np.float32),
            truth_solar_kW.astype(np.float32), truth_cons_kWh.astype(np.float32),
            target_solar, target_cons)
