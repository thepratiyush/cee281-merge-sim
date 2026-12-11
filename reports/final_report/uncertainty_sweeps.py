"""Final report, CEE 281 uncertainty analysis: the baseline vs controlled comparison rerun with 10 seeds.

Seeds 1-3 repeat the final-presentation runs (a reproducibility check); seeds 4-10 are new.
Run from the repo root:  python reports/final_report/uncertainty_sweeps.py
Writes reports/final_report/tables/sweep_ctrl_demand_10seeds.csv
"""
from __future__ import annotations
import sys
from pathlib import Path
import pandas as pd
HERE = Path(__file__).resolve().parent
REPO = HERE.parents[1]
sys.path.insert(0, str(REPO)); sys.path.insert(0, str(REPO / "reports" / "final"))
import final_sweeps as fs  # noqa: E402
from simtools import bridge as st  # noqa: E402

SEEDS = range(1, 11)

def configs():
    c = []
    for cname, cp in fs.CASES.items():
        for dname, (qa, qb) in fs.DEMANDS.items():
            c += [fs._cfg(s, dict(case=cname, demand=dname, qA=qa, qB=qb, seed=s), flow=qa, ramp=qb, **cp) for s in SEEDS]
    return c

if __name__ == "__main__":
    out = HERE / "tables"; out.mkdir(exist_ok=True)
    cfgs = configs(); labels = [c.pop("_label") for c in cfgs]
    res = st.run_many(cfgs)
    rows = []
    for o, l in zip(res, labels):
        r = st.summary_row(o, **l); r.update(o["safety"]); rows.append(r)
    pd.DataFrame(rows).to_csv(out / "sweep_ctrl_demand_10seeds.csv", index=False)
    print("done", len(rows))
