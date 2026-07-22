# Romanian Prosumer Energy Management

This is the source code for my Bachelor's thesis in Computer Science at
**Babeș-Bolyai University, Faculty of Mathematics and Computer Science**,
Cluj-Napoca. The thesis was defended in the session july 2026 and received the **maximum grade of 10**.

## What the project is about

![img.png](img.png)

The thesis looks at how a Romanian household that both produces and consumes
electricity (a *prosumer*, typically one with rooftop solar panels) can plan its
day to save money and rely less on the grid. The idea in short: forecast how much
solar energy the house will generate and how much it will use, then decide when to
run the flexible appliances so they line up with the cheap, self-produced energy.

The system has two main parts:

- **Forecasting** — two LSTM neural networks, one for solar generation and one for
  household consumption, both trained on real time-series data.
- **Scheduling** — a reinforcement learning agent (PPO) that decides when to run
  the appliances. A classic MILP optimiser is included as a reference point, so the
  learned policy can be compared against a known "textbook" optimum.

Everything comes together in a small demo app that behaves like a real consumer
product: you pick a day, look at the forecast, and see the suggested plan.

## What's in this repository

```
prosumer_app/     The Streamlit demo app (the live prosumer scheduler)
notebooks/
  01-models/      Training and modelling notebooks:
                    - solar_forecasting_lstm.ipynb
                    - consumption_forecasting_lstm.ipynb
                    - ppo_oneshot_scheduler.ipynb   (the RL scheduler)
                    - milp_reference.ipynb          (MILP baseline)
  02-evaluation/  edge_cases.ipynb — stress tests and corner cases
tests/            test_pipeline.py — automated checks for the pipeline
requirements.txt  All Python dependencies
thesis.pdf              The full written thesis
thesis_presentation.pdf The defence slides
```

## How to run it

Python 3.10 or newer needed.

```bash
# 1. (recommended) create and activate a virtual environment
python -m venv .venv
source .venv/bin/activate        

# 2. install the dependencies
pip install -r requirements.txt

# 3. launch the demo app
streamlit run prosumer_app/main.py
```

The app opens in your browser. From there you can browse forecasts, adjust the
appliance plan, and see how the schedule shifts consumption towards the hours when
the house produces its own solar energy.

To retrain the models or reproduce the results, open the notebooks in
`notebooks/01-models/` and run them from top to bottom.

## A quick note

This code was written as academic work for a thesis, not as a commercial product.
It is meant to demonstrate the ideas clearly and to reproduce the results reported
in the paper. Feel free to read through it, run it, and use it as a reference.

---

*Eduard-David Jitareanu — UBB-FMI, Computer Science, 2026.*
