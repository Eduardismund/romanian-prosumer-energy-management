"""Schedulers, cost simulation, and per-hour energy flows."""
from __future__ import annotations

import numpy as np

from config import (APPLIANCES, CONS_SCALE, HORIZON, PRICE_BUY, PRICE_SELL,
                    SOLAR_SCALE)


def simulate_day(solar, cons, start_hours):
    running = np.zeros(HORIZON, np.float32)
    for i, name in enumerate(APPLIANCES.keys()):
        s = int(start_hours[i])
        d = APPLIANCES[name]["duration"]
        running[s:s + d] += APPLIANCES[name]["power"]
    total = 0.0
    for t in range(HORIZON):
        net = float(solar[t]) - (float(cons[t]) + running[t])
        if net < 0:
            total += abs(net) * PRICE_BUY
        else:
            total -= net * PRICE_SELL
    return total


def ppo_schedule(ppo_model, solar, cons):
    obs = np.concatenate([solar / SOLAR_SCALE, cons / CONS_SCALE]).astype(np.float32)
    action, _ = ppo_model.predict(obs, deterministic=True)
    return [int(a) for a in action]


def greedy_schedule(solar, cons):
    names = list(APPLIANCES.keys())
    ordered = sorted(names, key=lambda a: APPLIANCES[a]["deadline"])
    occ = np.zeros(HORIZON, np.float32)
    sched = {}
    for a in ordered:
        cfg = APPLIANCES[a]
        latest = cfg["deadline"] - cfg["duration"]
        best_h, best_cost = 0, float("inf")
        for h in range(latest + 1):
            c = 0.0
            for dt in range(cfg["duration"]):
                t = h + dt
                net = float(solar[t]) - (float(cons[t]) + occ[t] + cfg["power"])
                c += abs(net) * PRICE_BUY if net < 0 else -net * PRICE_SELL
            if c < best_cost:
                best_cost, best_h = c, h
        sched[a] = best_h
        for dt in range(cfg["duration"]):
            occ[best_h + dt] += cfg["power"]
    return [sched[a] for a in names]


def random_cost_avg(solar, cons, n=10):
    names = list(APPLIANCES.keys())
    rng = np.random.default_rng(42)
    bounds = [APPLIANCES[a]["deadline"] - APPLIANCES[a]["duration"] + 1 for a in names]
    costs = []
    for _ in range(n):
        action = [int(rng.integers(0, b)) for b in bounds]
        costs.append(simulate_day(solar, cons, action))
    return float(np.mean(costs))


def compute_flows(solar, cons, sched):
    """Returns (solar_used, grid_bought, solar_exported, appliance_load), each 24-long."""
    running = np.zeros(HORIZON, np.float32)
    for i, name in enumerate(APPLIANCES.keys()):
        s = int(sched[i])
        d = APPLIANCES[name]["duration"]
        running[s:s + d] += APPLIANCES[name]["power"]

    total_load = cons + running
    solar_used = np.minimum(solar, total_load)
    grid_bought = np.maximum(total_load - solar, 0.0)
    solar_exported = np.maximum(solar - total_load, 0.0)
    return solar_used, grid_bought, solar_exported, running


def self_sufficiency_pct(solar_used, total_load):
    s = float(solar_used.sum())
    t = float(total_load.sum())
    return 0.0 if t < 1e-6 else (s / t) * 100.0
