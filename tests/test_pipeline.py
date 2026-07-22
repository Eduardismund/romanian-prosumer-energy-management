"""Tests for the scheduling pipeline.

The pure-Python tests (cost simulator, deadline feasibility, greedy baseline)
always run. The integration tests load the trained models and are skipped if
keras / stable-baselines3 or the model files aren't available.
"""
from __future__ import annotations

import json
import unittest
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parent.parent
RES_DIR = ROOT / "results"
MODELS_DIR = ROOT / "models"

# Appliance specs, tariff and horizon (kept in sync with the PPO notebook).
APPLIANCES = {
    "washing_machine": {"power": 2.0, "duration": 2, "deadline": 20},
    "dishwasher":      {"power": 1.8, "duration": 2, "deadline": 22},
    "ev_charger":      {"power": 3.5, "duration": 4, "deadline": 24},
}
APPLIANCE_NAMES = list(APPLIANCES.keys())
PRICE_BUY = 0.88
PRICE_SELL = 0.15
HORIZON = 24


def simulate_day(start_hours, solar, cons):
    """Daily grid cost for a schedule, same arithmetic as the environment."""
    start_hours = np.asarray(start_hours, dtype=int)
    solar = np.asarray(solar, dtype=np.float32)
    cons = np.asarray(cons, dtype=np.float32)

    running = np.zeros(HORIZON, dtype=np.float32)
    for i, name in enumerate(APPLIANCE_NAMES):
        s = int(start_hours[i])
        d = APPLIANCES[name]["duration"]
        running[s:s + d] += APPLIANCES[name]["power"]

    total_cost = 0.0
    for t in range(HORIZON):
        net = float(solar[t]) - (float(cons[t]) + running[t])
        if net < 0:
            total_cost += abs(net) * PRICE_BUY
        else:
            total_cost -= net * PRICE_SELL
    return total_cost


def is_deadline_feasible(start_hours):
    for i, name in enumerate(APPLIANCE_NAMES):
        s = int(start_hours[i])
        d = APPLIANCES[name]["duration"]
        if s < 0 or s + d > APPLIANCES[name]["deadline"]:
            return False
    return True


def greedy_schedule(solar, cons):
    """Greedy baseline: place each appliance (in deadline order) at its cheapest
    feasible start. Same logic as the greedy in the MILP notebook."""
    solar = np.asarray(solar, dtype=np.float32)
    cons = np.asarray(cons, dtype=np.float32)
    occupancy = np.zeros(HORIZON, dtype=np.float32)
    ordered = sorted(APPLIANCES.items(), key=lambda kv: kv[1]["deadline"])
    chosen = {}
    for name, cfg in ordered:
        latest = cfg["deadline"] - cfg["duration"]
        best_h, best_cost = 0, float("inf")
        for h in range(latest + 1):
            hcost = 0.0
            for dt in range(cfg["duration"]):
                t = h + dt
                net = solar[t] - (cons[t] + occupancy[t] + cfg["power"])
                hcost += abs(net) * PRICE_BUY if net < 0 else -net * PRICE_SELL
            if hcost < best_cost:
                best_cost, best_h = hcost, h
        chosen[name] = best_h
        for dt in range(cfg["duration"]):
            occupancy[best_h + dt] += cfg["power"]
    return tuple(chosen[n] for n in APPLIANCE_NAMES)


class CostSimulatorTests(unittest.TestCase):

    def test_zero_solar_zero_consumption_no_appliances(self):
        # No solar, all three appliances at hour 0: everything is bought.
        # Hours 0-1 draw all three (7.3 kW), hours 2-3 the EV alone (3.5 kW).
        cost = simulate_day((0, 0, 0), np.zeros(HORIZON), np.zeros(HORIZON))
        expected = (2 * 7.3 + 2 * 3.5) * PRICE_BUY
        self.assertAlmostEqual(cost, expected, places=5)

    def test_excess_solar_yields_negative_cost(self):
        # Far more solar than load, so every hour exports and the day earns money.
        solar = 10.0 * np.ones(HORIZON)
        cost = simulate_day((0, 0, 0), solar, np.zeros(HORIZON))
        expected = (-2 * 2.7 - 2 * 6.5 - 20 * 10.0) * PRICE_SELL
        self.assertAlmostEqual(cost, expected, places=5)

    def test_milp_schedules_feasible_and_plausible(self):
        # We don't store the per-case forecasts, so just check the saved MILP
        # schedules respect the deadlines and the costs stay plausible.
        path = RES_DIR / "milp_baseline.json"
        if not path.exists():
            self.skipTest("results/milp_baseline.json not present")
        milp = json.loads(path.read_text())
        for c in milp["per_case"]:
            s = c["milp_schedule"]
            sh = (s["washing_machine"], s["dishwasher"], s["ev_charger"])
            self.assertTrue(is_deadline_feasible(sh), f"case {c['case']}: {sh}")
            self.assertLess(c["milp_cost"], 30.0)


class ScheduleFeasibilityTests(unittest.TestCase):

    def test_action_space_bounds_imply_feasibility(self):
        # Durations 2/2/4 and deadlines 20/22/24 give valid starts [0,18], [0,20],
        # [0,20] -> MultiDiscrete([19, 21, 21]); every action in range is feasible.
        max_starts = tuple(
            APPLIANCES[n]["deadline"] - APPLIANCES[n]["duration"] + 1
            for n in APPLIANCE_NAMES
        )
        self.assertEqual(max_starts, (19, 21, 21))
        for w in (0, 18):
            for d in (0, 20):
                for e in (0, 20):
                    self.assertTrue(is_deadline_feasible((w, d, e)))

    def test_out_of_bounds_action_flagged(self):
        self.assertFalse(is_deadline_feasible((19, 0, 0)))   # washer too late
        self.assertFalse(is_deadline_feasible((0, 21, 0)))   # dishwasher too late
        self.assertFalse(is_deadline_feasible((0, 0, 21)))   # EV too late


class GreedyBaselineTests(unittest.TestCase):

    def test_greedy_schedule_is_feasible(self):
        rng = np.random.default_rng(0)
        for _ in range(20):
            solar = rng.uniform(0, 4, HORIZON).astype(np.float32)
            cons = rng.uniform(0.2, 1.5, HORIZON).astype(np.float32)
            self.assertTrue(is_deadline_feasible(greedy_schedule(solar, cons)))

    def test_greedy_no_worse_than_random_on_average(self):
        rng = np.random.default_rng(42)
        greedy_costs, random_costs = [], []
        for _ in range(50):
            solar = rng.uniform(0, 4, HORIZON).astype(np.float32)
            cons = rng.uniform(0.2, 1.5, HORIZON).astype(np.float32)
            greedy_costs.append(simulate_day(greedy_schedule(solar, cons), solar, cons))
            action = (int(rng.integers(0, 19)),
                      int(rng.integers(0, 21)),
                      int(rng.integers(0, 21)))
            random_costs.append(simulate_day(action, solar, cons))
        self.assertLess(np.mean(greedy_costs), np.mean(random_costs))


def _ml_deps_available():
    try:
        import keras  # noqa: F401
        from stable_baselines3 import PPO  # noqa: F401
        return True
    except Exception:
        return False


@unittest.skipUnless(_ml_deps_available(), "keras / stable-baselines3 not installed")
class EndToEndIntegrationTests(unittest.TestCase):

    @classmethod
    def setUpClass(cls):
        import io
        import pickle
        import keras
        import torch
        from stable_baselines3 import PPO

        if not (MODELS_DIR / "lstm_solar_final.keras").exists():
            raise unittest.SkipTest("trained models not present in models/")

        # SB3 hands torch.load a ZipExtFile that torch >=2.6 refuses to read;
        # buffering it through BytesIO gets the load through.
        _orig_load = torch.load

        def _load(f, *args, **kwargs):
            if hasattr(f, "read") and not isinstance(f, io.BytesIO):
                f = io.BytesIO(f.read())
            kwargs.setdefault("weights_only", False)
            return _orig_load(f, *args, **kwargs)

        torch.load = _load

        cls.solar_model = keras.models.load_model(str(MODELS_DIR / "lstm_solar_final.keras"))
        cls.cons_model = keras.models.load_model(str(MODELS_DIR / "lstm_consumption_baseline_final.keras"))
        cls.ppo = PPO.load(str(MODELS_DIR / "ppo_scheduler_oneshot_v2_final"))
        with open(MODELS_DIR / "scaler_solar_final.pkl", "rb") as f:
            cls.solar_scaler = pickle.load(f)
        with open(MODELS_DIR / "scaler_consumption_baseline.pkl", "rb") as f:
            cls.cons_scaler = pickle.load(f)

    def test_solar_model_shapes(self):
        self.assertEqual(self.solar_model.input_shape[1], 168)
        self.assertEqual(self.solar_model.output_shape[-1], 24)
        self.assertEqual(self.solar_scaler.n_features_in_, self.solar_model.input_shape[-1])

    def test_consumption_model_shapes(self):
        self.assertEqual(self.cons_model.input_shape[1], 168)
        self.assertEqual(self.cons_model.output_shape[-1], 24)
        self.assertEqual(self.cons_scaler.n_features_in_, self.cons_model.input_shape[-1])

    def test_ppo_action_space(self):
        from gymnasium import spaces
        self.assertIsInstance(self.ppo.action_space, spaces.MultiDiscrete)
        self.assertTrue(np.array_equal(self.ppo.action_space.nvec, [19, 21, 21]))

    def test_ppo_predict_returns_feasible_schedule(self):
        rng = np.random.default_rng(0)
        obs = rng.uniform(0, 1, 48).astype(np.float32)
        action, _ = self.ppo.predict(obs, deterministic=True)
        self.assertEqual(action.shape, (3,))
        self.assertTrue(is_deadline_feasible(tuple(action)))


if __name__ == "__main__":
    unittest.main(verbosity=2)
