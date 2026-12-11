# cee281-merge-sim

Microsimulation of a two-lane freeway with one metered on-ramp, for UCLA CEE C281 (Fall 2026) by Colin and Pratiyush. Cars follow IDM and change lanes with MOBIL. We test how ramp demand, time gap, meter wait, speed and a lane-blocking crash change people delivered and safety (TET*, hard braking), and compare a fixed 2 s zipper-merge baseline with a ramp-priority controller.

## Layout

| Path | Contents |
| --- | --- |
| `stage1_one_lane_road/`, `stage2_zipper_merge/` | Earlier browser simulators |
| `stage3_two_lane_merge/` | Final simulator (`two_lane_merge.html`), side-by-side `demo.html`, model checks (`stage3_tests.ipynb`) |
| `simtools/` | Runs the Stage 3 HTML model headless from Python (`bridge.py` → `sim_runner.js`) |
| `reports/midterm/` | H1–H4 sweeps (`sweeps.py`) and figures (`midterm_figures.ipynb`) |
| `reports/final/` | H5, H6, lane-change/geometry and controller sweeps (`final_sweeps.py`) and figures (`final_figures.ipynb`) |
| `reports/final_report/` | Final report figures 2–6 and Table 4 (`report_figures.py`), 10-seed controller comparison (`uncertainty_sweeps.py`) |

## Setup

Python 3.10+ and Node.js 18+.

```bash
git clone https://github.com/thepratiyush/cee281-merge-sim.git
cd cee281-merge-sim
pip install -r requirements.txt
```

Open any `.html` file in a browser to watch a run. From Python:

```python
from simtools.bridge import run_stage3
out = run_stage3({"flow": 2800, "ramp": 600, "rprio": True, "meter": 6, "qflush": True}, duration_s=3600, seed=1)
```

## Reproduce the report

Sweep results are cached as CSVs, so this rebuilds every figure and table in seconds:

```bash
python reports/final_report/report_figures.py                                              # Fig. 2–6, Table 4
jupyter nbconvert --to notebook --execute --inplace reports/midterm/midterm_figures.ipynb  # Fig. 1, D1–D4
jupyter nbconvert --to notebook --execute --inplace reports/final/final_figures.ipynb      # Fig. D5
```

To rerun the simulations, run the sweep scripts first (about 70 min on 2 cores):

```bash
python reports/midterm/sweeps.py
python reports/final/final_sweeps.py
python reports/final_report/uncertainty_sweeps.py
```

| Report figure | File |
| --- | --- |
| Fig. 1 Layout | `reports/midterm/figures/fig00_system_layout` |
| Fig. 2 H1 capacity | `reports/final_report/figures/fig2_h1_capacity` |
| Fig. 3 H2 time gap, H5 speed | `reports/final_report/figures/fig3_h2_h5_tradeoffs` |
| Fig. 4 H4 metering | `reports/final_report/figures/fig4_h4_metering` |
| Fig. 5 H6 incidents | `reports/final_report/figures/fig5_h6_incidents` |
| Fig. 6 Controller comparison | `reports/final_report/figures/fig6_controller_comparison` |
| Fig. D1–D4 | `reports/midterm/figures/fig07`, `fig15`, `fig16`, `fig14` |
| Fig. D5 All designs | `reports/final/figures/f7_tradeoff_frontier` |

## Hypotheses

| | Test | Prediction |
| --- | --- | --- |
| H1 | Capacity | Merge saturates near q_B ≈ 665 veh/h; output levels off at ≥ 85% of capacity |
| H2 | Time gap 1.0 → 0.8 s | People delivered and TET* each rise ≥ 20% |
| H3 | Waves | Jams travel upstream at −15 to −20 km/h |
| H4 | Metering | A wait above 2 s raises people delivered ≥ 5% |
| H5 | Speed 35 → 75 mph | People delivered rise ≥ 27%; fatal-crash risk ≥ 4× |
| H6 | Incidents | A 1 h one-lane blockage cuts people delivered ≥ 50% above one lane's capacity |

The midterm folder keeps its original seven-hypothesis numbering (its H6 is the lane-change test, its H7 the incident test).

## Final model changes

Marked "final-report fix" in `two_lane_merge.html`: emergency braking up to 30 ft/s² to stop overlaps at 75 mph, a deadlock fix at the merge, a ramp-priority option (`rprio`), a queue flush that drops the meter to 2 s at 16 of 20 stored cars (`qflush`), and an occupancy test for breakdowns.
