"""Final-report experiments (H5, H6, lane-change/geometry, controller, plus H1-H4 reruns), run on the fixed Stage 3 HTML model.

What changed in the model since the midterm (stage3_two_lane_merge/two_lane_merge.html):
  1. High-speed overlap fix: emergency braking up to 30 ft/s^2 (9.1 m/s^2) when the 20 ft/s^2 cap cannot avoid a collision,
     and a waiting ramp car is seen from the stopping distance at comfortable braking (was a fixed 250 ft).
  2. Merge deadlock fix: a stopped follower waiting for a ramp car at the lane end lets it in.
  3. Ramp-priority setting (P.rprio): main-road cars yield to the front ramp car, with no hold-to-end and no one-car-each limit.
  4. Breakdown test uses occupancy > 26% as well as speed.

`load_or_run(name)` caches one row per run in tables/sweep_<name>.csv. Delete a CSV (or rerun=True) to run it again.
Run from the repo root:  python reports/final/final_sweeps.py [name ...]
"""
from __future__ import annotations

import sys
from pathlib import Path

import pandas as pd

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[1]
sys.path.insert(0, str(REPO))
from simtools import bridge as st  # noqa: E402

TABLES = HERE / "tables"
SEEDS = (1, 2, 3)
BASE = dict(crash=0)
DESIGN = dict(flow=2800, ramp=600)          # congested design point (H2, lane-change tests)
# Baseline vs controlled cases (final presentation). Baseline = midterm default: zipper merge, fixed 2 s meter, no fallback.
CASES = {"baseline": dict(rprio=False, meter=2, qflush=False),
         "priority": dict(rprio=True, meter=2, qflush=False),
         "priority+meter": dict(rprio=True, meter=6, qflush=True)}
DEMANDS = {"low": (1800, 300), "nominal": (2800, 600), "high ramp": (2800, 900), "high main": (3600, 600)}
H6_X = (1000, 1400, 1800, 2200, 2600, 3000, 3400, 3800)   # crash positions, m (one per seed)


def _cfg(seed, label, **params):
    return dict(params={**BASE, **params}, seed=seed, _label=label)


def configs(name: str) -> list[dict]:
    c = []
    if name == "h5_speed":           # H5: mean desired speed 35 / 55 / 75 mph, 5 seeds
        for v in (35, 55, 75):
            c += [_cfg(s, dict(v=v), flow=3600, ramp=600, mean=v) for s in (1, 2, 3, 4, 5)]
    elif name == "lc_oneway":        # lane-change/geometry: one factor at a time, zipper vs ramp priority
        runs = [("default", "-", {})]
        runs += [("bsafe", v, dict(bsafe=v)) for v in (6, 9, 20)]
        runs += [("lc", "off", dict(lc=False))]
        runs += [("rlen", v, dict(rlen=v)) for v in (200, 700, 1000)]
        runs += [("rampm", v, dict(rampm=v)) for v in (2000, 3000)]
        for pr in (False, True):
            for f, v, p in runs:
                c += [_cfg(s, dict(factor=f, value=v, rprio=pr), **DESIGN, rprio=pr, **p) for s in SEEDS]
    elif name == "geometry_grid":          # geometry: acceleration lane x meter wait, zipper vs ramp priority, q_B = 900 so the meter can bind
        for pr in (False, True):
            for L in (200, 400, 700, 1000):
                for m in (2, 3, 4, 6):
                    c += [_cfg(s, dict(rlen=L, meter=m, rprio=pr), flow=2800, ramp=900, rlen=L, meter=m, rprio=pr) for s in SEEDS]
    elif name == "h4_prio":          # H4 rerun: meter sweep, zipper vs ramp priority, q_B = 900
        for pr in (False, True):
            for q in (2800, 3200):
                for m in (2, 3, 4, 6, 8, 12):
                    c += [_cfg(s, dict(qA=q, meter=m, rprio=pr), flow=q, ramp=900, meter=m, rprio=pr) for s in SEEDS]
    elif name == "h6_incident":      # H6: one lane blocked at t = 30 min, 2 h runs, 8 positions (one per seed)
        for clear in (0, 0.25, 0.5, 1.0):
            for i, x in enumerate(H6_X, start=1):
                cfg = _cfg(i, dict(clear_h=clear, crash_x_m=x if clear else None, lane=i % 2), flow=2000, ramp=300, clear=clear or 1.0)
                cfg["duration_s"] = 7200
                if clear:
                    cfg["crash_at"] = dict(t_s=1800, x_m=x, lane=i % 2)
                c.append(cfg)
    elif name == "h6_high":          # H6 extension: same incidents at q_A = 3,000 veh/h, above what one lane can carry
        for clear in (0, 0.5, 1.0):
            for i, x in enumerate(H6_X, start=1):
                cfg = _cfg(i, dict(clear_h=clear, crash_x_m=x if clear else None, lane=i % 2), flow=3000, ramp=300, clear=clear or 1.0)
                cfg["duration_s"] = 7200
                if clear:
                    cfg["crash_at"] = dict(t_s=1800, x_m=x, lane=i % 2)
                c.append(cfg)
    elif name == "ctrl_demand":      # baseline vs controlled under nominal and changed demand
        for cname, cp in CASES.items():
            for dname, (qa, qb) in DEMANDS.items():
                c += [_cfg(s, dict(case=cname, demand=dname, qA=qa, qB=qb), flow=qa, ramp=qb, **cp) for s in SEEDS]
    elif name == "ctrl_incident":    # baseline vs controlled under a failure: one lane blocked 0.5 h at q_A = 3,000
        for cname, cp in CASES.items():
            for clear in (0, 0.5):
                for i, x in enumerate(H6_X, start=1):
                    cfg = _cfg(i, dict(case=cname, clear_h=clear, crash_x_m=x if clear else None, lane=i % 2), flow=3000, ramp=300, clear=clear or 1.0, **cp)
                    cfg["duration_s"] = 7200
                    if clear:
                        cfg["crash_at"] = dict(t_s=1800, x_m=x, lane=i % 2)
                    c.append(cfg)
    elif name == "rerun_demand":     # H1 plateau, fixed model
        for q in (1200, 1800, 2400, 3000, 3600, 4400):
            c += [_cfg(s, dict(qA=q, qB=200), flow=q, ramp=200) for s in SEEDS]
    elif name == "rerun_ramp":       # H1 displacement, fixed model
        for q in (0, 300, 600, 900, 1200):
            c += [_cfg(s, dict(qA=3200, qB=q), flow=3200, ramp=q) for s in SEEDS]
    elif name == "rerun_T":          # H2 time gap, fixed model
        for T in (0.8, 1.0, 1.5, 2.0):
            c += [_cfg(s, dict(T=T), **DESIGN, headway=T) for s in SEEDS]
    else:
        raise ValueError(name)
    return c


def _row(out, label):
    r = st.summary_row(out, **label)
    r.update(out["safety"])
    r["crash_x_m_actual"] = (out.get("crash_event") or {}).get("x_m")
    # H6: vehicles and people exited between t = 30 min and the end of the run (the incident window)
    log = out.get("exit_log") or []
    a = next((e for e in log if e[0] >= 1800), None)
    if a and log:
        hrs = (log[-1][0] - a[0]) / 3600
        r["win_people_vph"] = (log[-1][2] - a[2]) / hrs
        r["win_veh_vph"] = (log[-1][1] - a[1]) / hrs
        r["win_people"] = log[-1][2] - a[2]
        r["exit_series"] = ";".join(str(e[1]) for e in log)   # vehicles exited by each 30 s mark (H6 deficit curves)
    return r


def run(name: str, workers: int | None = None) -> pd.DataFrame:
    cfgs = configs(name)
    labels = [c.pop("_label") for c in cfgs]
    outs = st.run_many(cfgs, workers=workers)
    return pd.DataFrame([_row(o, l) for o, l in zip(outs, labels)])


def load_or_run(name: str, rerun: bool = False, workers: int | None = None) -> pd.DataFrame:
    TABLES.mkdir(exist_ok=True)
    f = TABLES / f"sweep_{name}.csv"
    if f.exists() and not rerun:
        return pd.read_csv(f)
    df = run(name, workers)
    df.to_csv(f, index=False)
    return df


ALL = ("h5_speed", "h6_incident", "h6_high", "lc_oneway", "h4_prio", "geometry_grid", "rerun_demand", "rerun_ramp", "rerun_T", "ctrl_demand", "ctrl_incident")

if __name__ == "__main__":
    import time
    for n in (sys.argv[1:] or ALL):
        t = time.time()
        d = load_or_run(n, rerun=True)
        print(n, len(d), "runs", f"{time.time()-t:.0f} s", "overlaps", int(d.neg_gaps.sum()),
              "conservation", int(d.main_balance.abs().sum() + d.ramp_balance.abs().sum()), flush=True)
