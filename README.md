# cee281-merge-sim

Microsimulation of a freeway on-ramp merge for UCLA CEE C181/C281 (Fall 2026), by Pratiyush and Colin. It tests how ramp metering, driver time gaps, merge geometry and incidents affect throughput and safety. The car-following model is IDM, the lane-change model is MOBIL, and the merge uses a zipper rule.

**Public repository:** [github.com/thepratiyush/cee281-merge-sim](https://github.com/thepratiyush/cee281-merge-sim)

## Repository layout

| Path | What it is |
| --- | --- |
| `stage1_one_lane_road/` | Stage 1: a one-lane road with IDM car following (browser simulator) |
| `stage2_zipper_merge/` | Stage 2: a one-lane road with an on-ramp, a ramp meter and a zipper merge |
| `stage3_two_lane_merge/` | Stage 3: a two-lane freeway merge with MOBIL lane changes and detectors, plus `stage3_tests.ipynb` (model checks) |
| `simtools/` | Runs the Stage 3 HTML model headless from Python (`bridge.py` → `sim_runner.js`), plus parameters and theory checks |
| `reports/midterm/` | `midterm_figures.ipynb` builds every midterm figure and table (H1–H4); `sweeps.py` defines the parameter sweeps |
| `reports/final/` | `final_figures.ipynb` builds the final figures and tables (H5–H7, the ramp-priority runs and the H1–H4 rerun check); `final_sweeps.py` defines those sweeps; `build_notebook.py` regenerates the notebook |
| `reports/final_report/` | `report_figures.py` creates the final report's numbered figures and controller-comparison table; `uncertainty_sweeps.py` runs its 10-seed analysis |

## Setup and run

Requirements: Python 3.10 or newer and Node.js 18 or newer. Node.js is used to run the HTML model headlessly from Python.

```bash
git clone https://github.com/thepratiyush/cee281-merge-sim.git
cd cee281-merge-sim
python3 -m venv .venv
source .venv/bin/activate          # Windows PowerShell: .venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
node --version                     # confirm v18+
```

Open any `.html` file in a browser to watch the simulation interactively. To run one simulation from Python:

```python
from simtools.bridge import run_stage3
out = run_stage3({"flow": 2800, "ramp": 600, "meter": 4.5}, duration_s=3600, seed=1)
```

The sweep scripts cache run results as CSV files under their respective `tables/` directories. The notebook `RERUN` setting defaults to `False`, so notebooks reuse existing sweep CSVs; set it to `True` to rerun those sweeps. The command-line sweep scripts force fresh runs.

## Model changes for the final report

Stage 3 (`two_lane_merge.html`) changed after the midterm. Each change is marked "final-report fix" in the code.

- **Emergency braking.** When the 20 ft/s² braking cap cannot avoid a collision, a car brakes as hard as it needs, up to 30 ft/s² (9.1 m/s²). This fixes the overlapping cars seen at 75 mph.
- **Earlier sight of a waiting ramp car.** Main-road cars react to a stopped ramp car from their stopping distance at comfortable braking (it was a fixed 250 ft).
- **No merge deadlock.** A stopped follower waiting for a ramp car at the end of the acceleration lane lets it in.
- **Ramp priority** (new checkbox, `rprio`). Main-road cars yield to the front ramp car. The hold-to-end and one-car-each zipper rules are off.
- **Breakdown test.** An interval counts as congested if its speed is below 60% of the mean desired speed or its occupancy is above 26%.
- **Speed slider** now goes to 75 mph.
- **Queue flush** (new checkbox, `qflush`). When ramp storage reaches 80% of n_max, the meter drops to 2 s per car until the queue falls.
- **URL presets and a scheduled crash** for demos, e.g. `two_lane_merge.html?flow=2800&ramp=900&rprio=1&meter=6&qflush=1&crashat=600&crashx=3000&compact=1`.

## Demo

Open `stage3_two_lane_merge/demo.html` in a browser. It runs the Stage 3 model twice, side by side: the baseline (zipper merge, fixed 2 s meter, no fallback) and the controlled design (ramp priority, 6 s meter, queue flush), under nominal demand, high ramp demand, high main-road demand and a lane-blocking crash. A recording is in `reports/final/demo/`.

## Reproduce the final report's figures and tables

Run commands from the repository root, in order. This full rebuild starts from simulations, regenerates the source tables and notebooks, then creates the numbered report figures and Table 4. The midterm sweep batch takes about 10–15 minutes, the final sweep batch about 30 minutes, and the 10-seed comparison about 25 minutes on a 2-core machine; actual runtime depends on hardware.

```bash
# 1. Regenerate midterm simulation results, figures, and tables used as final-report inputs.
python reports/midterm/sweeps.py
jupyter nbconvert --to notebook --execute --inplace reports/midterm/midterm_figures.ipynb

# 2. Regenerate final sweep results and the final-results notebook figures/tables.
python reports/final/final_sweeps.py
jupyter nbconvert --to notebook --execute --inplace reports/final/final_figures.ipynb

# 3. Regenerate the report's 10-seed controller comparison and numbered outputs.
python reports/final_report/uncertainty_sweeps.py
python reports/final_report/report_figures.py
```

`reports/final/final_figures.ipynb` is already included. To recreate it from its generator before executing it, run `python reports/final/build_notebook.py`.

The final report's numbered outputs are written to `reports/final_report/figures/` as both PNG and PDF:

| Output | Main subject |
| --- | --- |
| `fig2_h1_capacity` | H1 capacity and throughput |
| `fig3_h2_h5_tradeoffs` | H2 time-gap and H5 speed/throughput/safety trade-offs |
| `fig4_h4_metering` | H4 ramp-metering effects |
| `fig5_h6_incidents` | Incident/blockage effects (the sweep source files retain their older `h7` names) |
| `fig6_controller_comparison` | Baseline versus ramp-priority control, including the 10-seed comparison |

`reports/final_report/tables/table_controller_comparison_10seeds.csv` is the generated summary table (means, paired 95% confidence intervals, and p-values); the underlying 10-seed runs are in `sweep_ctrl_demand_10seeds.csv`. The final-results notebook also writes its supporting figures and tables to `reports/final/figures/` and `reports/final/tables/`.

If the sweep CSVs already exist and only the report outputs need refreshing, execute both notebooks and then run steps 3 above. This requires the sweep CSVs to be present.

## What the report tests

The model represents a two-lane freeway, an on-ramp, and their merge. IDM determines car-following, MOBIL governs lane changes, and the merge logic can use a zipper rule or ramp priority. The experiments vary demand, time gap, meter wait, acceleration-lane geometry, desired speed, and incident conditions. Throughput is reported as people delivered per hour; safety-related measures include time exposed to TTC below 2 seconds (TET*) and hard braking per 1,000 vehicle-miles.

| Hypothesis / analysis | Main question |
| --- | --- |
| H1 | Where does the merge reach its capacity, and how does delivered throughput plateau as demand increases? |
| H2 | How do shorter car-following time gaps affect throughput and conflict exposure? |
| H3 | How fast do traffic waves travel, and does a braking disturbance amplify or fade across vehicles? |
| H4 | Does ramp metering improve performance, and how does that depend on the merge rule? |
| H5 | Do higher desired speeds increase delivered throughput in proportion to theoretical capacity, and what is the modeled safety trade-off? |
| H6 | How do lane-change settings, merge geometry, and ramp priority affect throughput and conflicts? |
| H7 | How do one-lane blockages affect throughput at different demand levels and blockage durations? |

Numbering differs between artifacts: the final-results notebook calls merge-geometry tests H6 and incidents H7, while the final report's incident figure is labeled H6 (`fig5_h6_incidents`); the incident sweep CSVs retain `h7` in their names. The final report also compares baseline, ramp priority, and ramp priority with a longer meter wait and queue flush across demand scenarios.
