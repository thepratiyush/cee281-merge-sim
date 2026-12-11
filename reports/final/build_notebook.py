"""Writes reports/final/final_figures.ipynb (run once; the notebook is the thing to open).

python reports/final/build_notebook.py && jupyter nbconvert --to notebook --execute --inplace reports/final/final_figures.ipynb
"""
from pathlib import Path

import nbformat as nbf

cells = []
md = lambda s: cells.append(nbf.v4.new_markdown_cell(s.strip()))
code = lambda s: cells.append(nbf.v4.new_code_cell(s.strip()))

md(r"""
# Final report and presentation: H5, H6 and controller results

**CEE C281 · Colin & Pratiyush · Stage 3 (final)**

The midterm notebook (`reports/midterm/midterm_figures.ipynb`) tested H1–H4. This notebook runs the work planned in the midterm's
Section 3.7 and 4.2 and draws every new figure for the final presentation and report.

**Model changes since the midterm** (`stage3_two_lane_merge/two_lane_merge.html`):

| Change | Why |
| --- | --- |
| Emergency braking up to 30 ft/s² (9.1 m/s²) when the 20 ft/s² cap cannot avoid a collision | A 75 mph run had cars overlapping (midterm 4.2, item 1) |
| A waiting ramp car is seen from the stopping distance at comfortable braking (was a fixed 250 ft) | Same: fast cars saw a stopped ramp car too late |
| A stopped follower waiting for a ramp car at the lane end lets it in | Found while fixing the above: at 75 mph the merge could deadlock |
| Ramp-priority setting (`rprio`): main-road cars yield to the front ramp car; no hold-to-end, no one-car-each limit | The zipper capped ramp inflow at ~585 veh/h and hid the meter (midterm 4.2, item 2) |
| Breakdown test also uses occupancy > 26% | Midterm 4.2: congestion used speed only |

At the default 30 mph settings the first three changes rarely act, so the H1–H4 results are rerun below as a check.

Runs: `reports/final/final_sweeps.py` (cached in `reports/final/tables/sweep_*.csv`; delete a CSV or set `RERUN = True` to run again).
""")

code(r"""
import sys, time, importlib
from pathlib import Path
import numpy as np, pandas as pd, matplotlib.pyplot as plt

REPO = Path.cwd().resolve()
while not (REPO / "simtools").exists() and REPO != REPO.parent:
    REPO = REPO.parent
sys.path.insert(0, str(REPO)); sys.path.insert(0, str(REPO / "reports" / "final"))
import simtools as st
from simtools import theory as th
import final_sweeps as fs; importlib.reload(fs)

FIG = REPO / "reports" / "final" / "figures"; FIG.mkdir(parents=True, exist_ok=True)
TAB = REPO / "reports" / "final" / "tables"; TAB.mkdir(parents=True, exist_ok=True)
MID = REPO / "reports" / "midterm" / "tables"
FT, MPH, KMH, PPC = 0.3048, 0.44704, 1.609344, 1.5

INK, MUTED, GRID = "#1f2328", "#59636e", "#d0d7de"
C1, C2, C3, C4, C5 = "#0072B2", "#D55E00", "#009E73", "#CC79A7", "#E69F00"
plt.rcParams.update({"figure.dpi": 110, "savefig.dpi": 200, "font.size": 10, "axes.titlesize": 11, "axes.titleweight": "bold",
                     "axes.labelcolor": INK, "axes.edgecolor": MUTED, "xtick.color": MUTED, "ytick.color": MUTED,
                     "axes.spines.top": False, "axes.spines.right": False, "axes.grid": True, "grid.color": GRID, "grid.alpha": .7,
                     "legend.frameon": False, "legend.fontsize": 8.5,
                     "font.family": "serif", "font.serif": ["Times New Roman", "Liberation Serif", "TeX Gyre Termes", "Nimbus Roman", "DejaVu Serif"],
                     "mathtext.fontset": "stix", "pdf.fonttype": 42, "ps.fonttype": 42})
import logging; logging.getLogger("matplotlib.font_manager").setLevel(logging.ERROR)

def save(fig, name):
    fig.savefig(FIG / f"{name}.png", bbox_inches="tight"); fig.savefig(FIG / f"{name}.pdf", bbox_inches="tight")
    print("saved", (FIG / f"{name}.png").relative_to(REPO))

def agg(df, by, cols):
    g = df.groupby(by)[cols]
    return g.mean().join(g.std(), rsuffix="_sd").reset_index()

CAP = lambda v_mph, T=1.0: th.idm_capacity(v_mph * MPH, T, 8 * FT, 15 * FT)[0]   # veh/h/lane at the code's IDM values
MET = ["people_vph", "tet_per_1000vmi", "hard_per_1000vmi", "severe_per_1000vmi", "forced_pct", "tight_pct", "merged_vph", "ramp_turned_away_vph"]
KEY = {}
""")

md("## Run (or load) every final sweep")
code(r"""
RERUN = False
T0 = time.time()
SW = {n: fs.load_or_run(n, rerun=RERUN) for n in fs.ALL}
qa = pd.DataFrame([dict(sweep=n, runs=len(d), overlap_steps=int(d.neg_gaps.sum()),
                        conservation_errors=int(d.main_balance.abs().sum() + d.ramp_balance.abs().sum())) for n, d in SW.items()])
qa.to_csv(TAB / "qa_final.csv", index=False); display(qa)
print(f"{qa.runs.sum()} runs; loaded/ran in {time.time()-T0:.0f} s")
""")

md(r"""
## Fig F1 — H5 speed limit: throughput gain versus capacity gain, and crash risk

H5: raising the mean desired speed from 35 to 75 mph raises people delivered by ≥ 27% (the IDM capacity gain), while fatal-crash risk rises ≥ 4×.
The Power Model puts injury crashes at (v₁/v₀)² and fatal crashes at (v₁/v₀)⁴. q_A = 3,600, q_B = 600 veh/h, 5 seeds.
""")
code(r"""
d = SW["h5_speed"].copy()
g5 = agg(d, "v", ["people_vph", "flow_D_vph", "trip_speed_mph", "tet_per_1000vmi", "hard_per_1000vmi", "severe_per_1000vmi"]).set_index("v")
g5["cap2_vph"] = [2 * CAP(v) for v in g5.index]
b = g5.loc[35]
g5["cap_gain_pct"] = 100 * (g5.cap2_vph / b.cap2_vph - 1)
g5["people_gain_pct"] = 100 * (g5.people_vph / b.people_vph - 1)
g5["injury_x_posted"] = (g5.index / 35) ** 2; g5["fatal_x_posted"] = (g5.index / 35) ** 4
g5["injury_x_trip"] = (g5.trip_speed_mph / b.trip_speed_mph) ** 2; g5["fatal_x_trip"] = (g5.trip_speed_mph / b.trip_speed_mph) ** 4
g5.round(2).to_csv(TAB / "f1_h5_speed.csv"); display(g5.round(1))

fig, axs = plt.subplots(1, 3, figsize=(13, 3.9)); x = np.array(g5.index); w = 5
ax = axs[0]
ax.bar(x - w/2, g5.cap_gain_pct, w, color=MUTED, label="IDM two-lane capacity (theory)")
ax.bar(x + w/2, g5.people_gain_pct, w, color=C1, label="people delivered (simulated)")
for xi, a_, b_ in zip(x[1:], g5.cap_gain_pct[1:], g5.people_gain_pct[1:]):
    ax.text(xi - w/2, a_ + .7, f"+{a_:.0f}%", ha="center", fontsize=8.5); ax.text(xi + w/2, b_ + .7, f"+{b_:.0f}%", ha="center", fontsize=8.5)
ax.set(xticks=x, xlabel="mean desired speed (mph)", ylabel="gain vs. 35 mph (%)", title="(a) Throughput gains about half of theory"); ax.legend(loc="upper left")
ax = axs[1]
ax.plot(x, g5.fatal_x_posted, "o-", color=C2, lw=2, label="fatal, posted speed (n = 4)")
ax.plot(x, g5.injury_x_posted, "o-", color=C5, lw=2, label="injury, posted speed (n = 2)")
ax.plot(x, g5.fatal_x_trip, "s--", color=C2, lw=1.4, label="fatal, simulated trip speed")
ax.plot(x, g5.injury_x_trip, "s--", color=C5, lw=1.4, label="injury, simulated trip speed")
ax.plot(x, 1 + g5.people_gain_pct / 100, "d-", color=C1, lw=1.6, label="people delivered (×)")
ax.set_yscale("log"); ax.set(xticks=x, xlabel="mean desired speed (mph)", ylabel="relative to 35 mph (×, log)", title="(b) Power Model: risk outruns throughput"); ax.legend(loc="upper left", fontsize=7.5)
ax = axs[2]
ax.errorbar(x, g5.hard_per_1000vmi, g5.hard_per_1000vmi_sd, fmt="o-", color=C4, lw=2, capsize=3, label="hard braking")
ax.errorbar(x, g5.tet_per_1000vmi, g5.tet_per_1000vmi_sd, fmt="s-", color=C2, lw=2, capsize=3, label="TET* (TTC < 2 s)")
ax.set(xticks=x, xlabel="mean desired speed (mph)", ylabel="per 1,000 veh-mi", title="(c) Surrogates: more hard braking"); ax.legend(loc="upper right")
fig.suptitle("H5 at q_A = 3,600, q_B = 600 veh/h (5 seeds, bars ±1 sd)", x=0.01, ha="left", fontsize=10, color=MUTED, fontweight="normal")
fig.tight_layout(); save(fig, "f1_h5_speed_limit"); plt.show()
KEY.update({"H5 capacity gain 35->75 %": round(g5.cap_gain_pct[75], 1), "H5 people gain 35->55 / 35->75 %": [round(g5.people_gain_pct[55], 1), round(g5.people_gain_pct[75], 1)],
            "H5 people/h 35/55/75": g5.people_vph.round(0).tolist(), "H5 trip speed mph 35/55/75": g5.trip_speed_mph.round(1).tolist(),
            "H5 injury x / fatal x at trip speed (75)": [round(g5.injury_x_trip[75], 1), round(g5.fatal_x_trip[75], 1)],
            "H5 hard braking per 1000 veh-mi 35/55/75": g5.hard_per_1000vmi.round(0).tolist(), "H5 TET* 35/55/75": g5.tet_per_1000vmi.round(0).tolist()})
""")

md(r"""
## Fig F2 — Exploratory: lane-change rule and geometry, zipper versus ramp priority

Exploratory test: a stricter lane-change rule (b_safe 13 → 6 ft/s²) cuts hard braking ≥ 30% and changes people delivered < 3%;
acceleration-lane length (200–1,000 ft) and merge location (2,000–3,000 m) change people delivered < 2%.
q_A = 2,800, q_B = 600 veh/h, 3 seeds; each factor run with the zipper rule and with ramp priority.
""")
code(r"""
ow = SW["lc_oneway"].copy(); ow["value"] = ow["value"].astype(str)
DEF = {"bsafe": 13, "rlen": 400, "rampm": 2500}
LAB = {"bsafe": "lane-change safe braking b_safe (ft/s²)", "rlen": "acceleration lane L_acc (ft)", "rampm": "merge location x_M (m)"}
parts = []
for f, dv in DEF.items():
    x = pd.concat([ow[ow.factor == f], ow[ow.factor == "default"].assign(factor=f, value=str(dv))]); x["x"] = x.value.astype(float); parts.append(x)
g6 = agg(pd.concat(parts), ["rprio", "factor", "x"], MET)
base6 = agg(ow[ow.factor == "default"], "rprio", MET).set_index("rprio")
g6["people_chg_pct"] = [100 * (r.people_vph / base6.loc[r.rprio, "people_vph"] - 1) for r in g6.itertuples()]
g6["hard_chg_pct"] = [100 * (r.hard_per_1000vmi / base6.loc[r.rprio, "hard_per_1000vmi"] - 1) for r in g6.itertuples()]
g6.round(2).to_csv(TAB / "f2_lane_change_oneway.csv", index=False)

fig, axs = plt.subplots(2, 3, figsize=(13, 5.2), sharey="row")
for j, f in enumerate(DEF):
    for pr, c, mk, lab in ((False, C1, "o", "zipper (default)"), (True, C2, "s", "ramp priority")):
        gg = g6[(g6.factor == f) & (g6.rprio == pr)].sort_values("x")
        for i, col in enumerate(["people_vph", "hard_per_1000vmi"]):
            axs[i, j].errorbar(gg.x, gg[col], gg[col + "_sd"], fmt=mk + "-", color=c, lw=2, capsize=3, label=lab)
    for i in range(2): axs[i, j].axvline(DEF[f], color=MUTED, lw=.8, ls=":")
    axs[1, j].set_xlabel(LAB[f])
axs[0, 0].set_ylabel("people delivered\n(people/h)"); axs[1, 0].set_ylabel("hard braking\n(per 1,000 veh-mi)")
axs[0, 0].set_ylim(4150, 5100); h_, l_ = axs[0, 0].get_legend_handles_labels(); fig.legend(h_, l_, loc="upper right", ncol=2, bbox_to_anchor=(0.99, 1.0))
fig.suptitle("Lane-change and geometry one-factor sweeps at q_A = 2,800, q_B = 600 veh/h (3 seeds, bars ±1 sd; dotted line = default)", x=0.01, ha="left", fontsize=10, color=MUTED, fontweight="normal")
fig.tight_layout(); save(fig, "f2_lane_change_geometry"); plt.show()

lc = agg(ow[ow.factor.isin(["default", "lc"])], ["rprio", "factor"], MET)
display(lc.round(1))
s = g6.set_index(["rprio", "factor", "x"])
geo = [(f, v) for f, v in (("rlen", 200.0), ("rlen", 700.0), ("rlen", 1000.0), ("rampm", 2000.0), ("rampm", 3000.0))]
for pr in (False, True):
    tag = "priority" if pr else "zipper"
    KEY[f"Lane change ({tag}) default people/h, hard, TET*"] = base6.loc[pr, ["people_vph", "hard_per_1000vmi", "tet_per_1000vmi"]].round(0).tolist()
    KEY[f"Lane change ({tag}) b_safe 6: people %, hard %"] = [round(s.loc[(pr, "bsafe", 6.0), "people_chg_pct"], 1), round(s.loc[(pr, "bsafe", 6.0), "hard_chg_pct"], 1)]
    KEY[f"Lane change ({tag}) geometry people % (L 200/700/1000, x_M 2000/3000)"] = [round(s.loc[(pr, f, v), "people_chg_pct"], 1) for f, v in geo]
    l0, l1 = lc.set_index(["rprio", "factor"]).loc[(pr, "default")], lc.set_index(["rprio", "factor"]).loc[(pr, "lc")]
    KEY[f"Lane change ({tag}) lane changes off: people %, hard %"] = [round(100 * (l1.people_vph / l0.people_vph - 1), 1), round(100 * (l1.hard_per_1000vmi / l0.hard_per_1000vmi - 1), 1)]
for k in [k for k in KEY if k.startswith("Lane change")]: print(k, KEY[k])
""")

md(r"""
## Fig F3 — Exploratory geometry grid: acceleration-lane length × meter wait, zipper versus ramp priority

q_A = 2,800, q_B = 900 veh/h (enough ramp demand that the meter can bind), 3 seeds per cell.
""")
code(r"""
gr = agg(SW["geometry_grid"], ["rprio", "rlen", "meter"], ["people_vph", "tet_per_1000vmi", "merged_vph", "ramp_turned_away_vph"])
gr.round(1).to_csv(TAB / "f3_geometry_grid.csv", index=False)
vmin, vmax = gr.people_vph.min(), gr.people_vph.max()
fig, axs = plt.subplots(1, 2, figsize=(10.5, 3.8))
for ax, pr, ttl in zip(axs, (False, True), ("(a) zipper (default)", "(b) ramp priority")):
    m = gr[gr.rprio == pr].pivot(index="rlen", columns="meter", values="people_vph").sort_index(ascending=False)
    im = ax.imshow(m.values, cmap="Blues", vmin=vmin, vmax=vmax, aspect="auto")
    for (i, j), v in np.ndenumerate(m.values):
        ax.text(j, i, f"{v:,.0f}", ha="center", va="center", fontsize=9, color="white" if v > vmin + .6 * (vmax - vmin) else INK)
    ax.set_xticks(range(m.shape[1]), m.columns); ax.set_yticks(range(m.shape[0]), m.index); ax.grid(False)
    ax.set(xlabel="meter wait (s/car)", ylabel="acceleration lane (ft)", title=ttl)
fig.colorbar(im, ax=axs, shrink=.85, label="people delivered (people/h)")
fig.suptitle("Geometry grid at q_A = 2,800, q_B = 900 veh/h (mean of 3 seeds per cell)", x=0.01, ha="left", fontsize=10, color=MUTED, fontweight="normal")
save(fig, "f3_geometry_grid"); plt.show()
for pr in (False, True):
    x = gr[gr.rprio == pr]; best = x.loc[x.people_vph.idxmax()]
    KEY[f"Geometry grid ({'priority' if pr else 'zipper'}) people range, best (L, meter)"] = [round(x.people_vph.min()), round(x.people_vph.max()), [int(best.rlen), best.meter]]
    print(KEY[f"Geometry grid ({'priority' if pr else 'zipper'}) people range, best (L, meter)"])
""")

md(r"""
## Fig F4 — H4 rerun: does the meter work once the merge rule stops hiding it?

The midterm found meter waits of 2–6 s did nothing, because the zipper capped ramp inflow at ~585 veh/h. Rerun with ramp priority.
q_B = 900 veh/h, 3 seeds.
""")
code(r"""
d = SW["h4_prio"].copy(); d["turned_pct"] = 100 * d.ramp_turned_away_vph / d.ramp_arrivals_vph
g4 = agg(d, ["rprio", "qA", "meter"], ["people_vph", "merged_vph", "turned_pct", "tet_per_1000vmi", "hard_per_1000vmi"])
g4.round(2).to_csv(TAB / "f4_h4_meter_priority.csv", index=False)
fig, axs = plt.subplots(1, 3, figsize=(13, 3.9))
sty = {(False, 2800): (C1, "o", "--"), (False, 3200): (C2, "s", "--"), (True, 2800): (C1, "o", "-"), (True, 3200): (C2, "s", "-")}
for (pr, qa_), gg in g4.groupby(["rprio", "qA"]):
    c, mk, ls = sty[(pr, qa_)]; lab = f"q_A = {qa_:,}, {'ramp priority' if pr else 'zipper'}"
    axs[0].errorbar(gg.meter, gg.people_vph, gg.people_vph_sd, fmt=mk + ls, color=c, lw=2 if pr else 1.3, capsize=3, label=lab, alpha=1 if pr else .7)
    axs[1].plot(gg.meter, gg.merged_vph, mk + ls, color=c, lw=2 if pr else 1.3, alpha=1 if pr else .7)
    axs[2].plot(gg.meter, gg.tet_per_1000vmi, mk + ls, color=c, lw=2 if pr else 1.3, alpha=1 if pr else .7)
for ax, yl, tt in zip(axs, ["people delivered (people/h)", "ramp cars merged (veh/h)", "TET* (veh·s per 1,000 veh-mi)"],
                      ["(a) Throughput", "(b) Ramp inflow", "(c) Conflict exposure"]):
    ax.set(xlabel="meter wait (s/car)", ylabel=yl, title=tt, xticks=[2, 3, 4, 6, 8, 12])
mx = np.array([4, 6, 8, 12]); axs[1].plot(mx, 3600 / mx, ":", color=INK, lw=1.2); axs[1].text(8.3, 470, "meter limit\n3,600 / wait", fontsize=8, color=INK)
axs[1].set_ylim(0, 950)
h_, l_ = axs[0].get_legend_handles_labels(); fig.legend(h_, l_, loc="lower center", ncol=4, bbox_to_anchor=(0.5, -0.06), fontsize=8.5)
fig.suptitle("H4 rerun at q_B = 900 veh/h: dashed = zipper rule, solid = ramp priority (3 seeds, bars ±1 sd)", x=0.01, ha="left", fontsize=10, color=MUTED, fontweight="normal")
fig.tight_layout(); save(fig, "f4_h4_meter_priority"); plt.show()
for (pr, qa_), gg in g4.groupby(["rprio", "qA"]):
    gg = gg.set_index("meter"); best = gg.people_vph.idxmax()
    KEY[f"H4 ({'priority' if pr else 'zipper'}, q_A {qa_}) people at 2 s, best wait, best people, gain %, merged at 2 s"] = [
        round(gg.people_vph[2]), best, round(gg.people_vph[best]), round(100 * (gg.people_vph[best] / gg.people_vph[2] - 1), 1), round(gg.merged_vph[2])]
for k in [k for k in KEY if k.startswith("H4")]: print(k, KEY[k])
""")

md(r"""
## Fig F5 — H6 incidents: people lost to a one-lane blockage, against D/D/1

H6: blocking one lane for 1 h cuts people delivered by ≥ 50% when demand exceeds one lane's capacity (window: 30 min to the end of a 2 h run).
q_B = 300 veh/h; one lane blocked from t = 30 min for 0.25, 0.5 or 1.0 h at 8 positions (1,000–3,800 m, alternating lanes),
each paired with the same seed and no crash. Run at q_A = 2,000 veh/h (the planned test, about one lane's capacity) and
q_A = 3,000 veh/h (well above one lane's capacity).
""")
code(r"""
def h6_table(d):
    d = d.copy(); base = d[d.clear_h == 0].set_index("seed")
    d["people_lost"] = [base.loc[r.seed, "win_people"] - r.win_people for r in d.itertuples()]
    d["loss_pct"] = [100 * (r.win_people / base.loc[r.seed, "win_people"] - 1) for r in d.itertuples()]
    def deficit(r):
        a = np.array([int(v) for v in r.exit_series.split(";")]); b = np.array([int(v) for v in base.loc[r.seed, "exit_series"].split(";")])
        n = min(len(a), len(b)); return (b[:n] - a[:n])
    d["max_delayed_veh"] = [deficit(r).max() if r.clear_h else 0 for r in d.itertuples()]
    d["deficit_end_veh"] = [deficit(r)[-1] if r.clear_h else 0 for r in d.itertuples()]
    return d[d.clear_h > 0], base

c_R = CAP(30)                               # one open lane, IDM capacity at the code's values
H6 = {}
for qa_, name in ((2000, "h6_incident"), (3000, "h6_high")):
    inc, base = h6_table(SW[name])
    g = agg(inc, "clear_h", ["loss_pct", "people_lost", "max_delayed_veh", "deficit_end_veh"]).set_index("clear_h")
    g["dd1_queue_veh"] = [th.dd1_queue(qa_, c_R, t) for t in g.index]          # (V - c_R) t_inc, Lecture 03
    g["base_people"] = base.win_people.mean()
    H6[qa_] = (inc, g)
    g.round(2).to_csv(TAB / f"f5_h6_qA{qa_}.csv"); display(g.round(1))
    KEY[f"H6 q_A {qa_}: loss % by duration {list(g.index)}"] = g.loss_pct.round(1).tolist()
    KEY[f"H6 q_A {qa_}: people lost per crash (L_inc)"] = g.people_lost.round(0).tolist()
    KEY[f"H6 q_A {qa_}: peak delayed veh / D/D/1 veh"] = [g.max_delayed_veh.round(0).tolist(), g.dd1_queue_veh.round(0).tolist()]
    KEY[f"H6 q_A {qa_}: baseline people in window"] = round(base.win_people.mean())

fig, axs = plt.subplots(1, 3, figsize=(13.5, 3.9))
ax = axs[0]; w = .36
for k, (qa_, c) in enumerate(((2000, C1), (3000, C2))):
    g = H6[qa_][1]; xs = np.array([{0.25: 0, 0.5: 1, 1.0: 2}[t] for t in g.index]) + (k - .5) * w
    ax.bar(xs, g.loss_pct, w, yerr=g.loss_pct_sd, color=c, capsize=3, label=f"q_A = {qa_:,} veh/h")
    for xi, v, sd in zip(xs, g.loss_pct, g.loss_pct_sd.fillna(0)): ax.text(xi + w * .52, v / 2 if v < -3 else v - 1.2, ("0.0%" if abs(v) < .05 else f"{v:+.1f}%"), ha="left", va="center", fontsize=8.5)
ax.axhline(-50, color=INK, ls="--", lw=1); ax.text(2.45, -49, "H6: −50%", fontsize=8, ha="right")
ax.set_xticks([0, 1, 2], ["0.25 h", "0.5 h", "1.0 h"]); ax.set(xlabel="lane blocked for", ylabel="people delivered vs. no crash (%)", title="(a) Loss in the 30–120 min window")
lo = min(H6[3000][1].loss_pct.min(), H6[2000][1].loss_pct.min()); ax.set_ylim(-55, 1); ax.legend(loc="lower left")
ax = axs[1]
for qa_, c in ((2000, C1), (3000, C2)):
    inc = H6[qa_][0]
    for t, ls in ((0.5, "--"), (1.0, "-")):
        gg = inc[inc.clear_h == t].sort_values("crash_x_m_actual")
        if len(gg): ax.plot(gg.crash_x_m_actual, gg.loss_pct, "o" + ls, color=c, lw=1.6, ms=4, label=f"{qa_:,}, {t:g} h")
ax.axvline(2500, color=MUTED, ls=":", lw=1); ax.text(2530, -33.5, "merge", fontsize=8, color=MUTED)
ax.set(xlabel="crash position (m)", ylabel="people delivered vs. no crash (%)", title="(b) Where the crash happens"); ax.legend(title="q_A, blocked for", loc="lower left", fontsize=7.5)
ax = axs[2]
for qa_, c in ((2000, C1), (3000, C2)):
    g = H6[qa_][1]
    ax.errorbar(g.index, g.max_delayed_veh, g.max_delayed_veh_sd, fmt="o-", color=c, lw=2, capsize=3, label=f"simulated, q_A = {qa_:,}")
    ax.plot(g.index, g.dd1_queue_veh, "s--", color=c, lw=1.2, alpha=.8, label=f"D/D/1, q_A = {qa_:,}")
ax.set(xlabel="lane blocked for (h)", ylabel="vehicles delayed (peak)", title="(c) Queue behind the crash vs. D/D/1", xticks=[0.25, 0.5, 1.0]); ax.legend(loc="upper left", fontsize=7.5)
fig.suptitle(f"H6: crash at t = 30 min, q_B = 300 veh/h, 2 h runs, 8 crash positions (bars ±1 sd; 0.25 h not run at 3,000). D/D/1 queue = (q_A − c_lane)·t_inc, c_lane = {c_R:,.0f} veh/h",
             x=0.01, ha="left", fontsize=10, color=MUTED, fontweight="normal")
fig.tight_layout(); save(fig, "f5_h6_incident"); plt.show()
""")

md(r"""
## Fig F6 — H1–H4 rerun on the fixed model (consistency check)

Same settings as the midterm sweeps. Differences show how much the fixes moved the midterm results.
""")
code(r"""
rows = []
dn, do = SW["rerun_demand"].groupby("qA").exited_vph.mean(), pd.read_csv(MID / "sweep_demand.csv").groupby("qA").exited_vph.mean()
rows.append(("H1 plateau: veh/h delivered at q_A = 4,400", do[4400], dn[4400]))
rn, ro = SW["rerun_ramp"].groupby("qB").people_vph.mean(), pd.read_csv(MID / "sweep_ramp.csv").groupby("qB").people_vph.mean()
rows.append(("H1 displacement: people/h at q_B = 300", ro[300], rn[300])); rows.append(("H1 displacement: people/h at q_B = 600", ro[600], rn[600]))
tn = SW["rerun_T"].groupby("T")[["people_vph", "tet_per_1000vmi"]].mean()
to = pd.read_csv(MID / "sweep_oneway.csv"); to = pd.concat([to[to.factor == "default"].assign(value="1.0"), to[to.factor == "T"]]); to["T"] = to.value.astype(float)
to = to.groupby("T")[["people_vph", "tet_per_1000vmi"]].mean()
for T in (0.8, 1.0, 1.5): rows.append((f"H2: people/h at T = {T} s", to.loc[T, "people_vph"], tn.loc[T, "people_vph"]))
rows.append(("H2: TET* ratio, T = 0.8 vs 1.0 s", to.loc[0.8, "tet_per_1000vmi"] / to.loc[1.0, "tet_per_1000vmi"], tn.loc[0.8, "tet_per_1000vmi"] / tn.loc[1.0, "tet_per_1000vmi"]))
m4 = SW["h4_prio"]; m4 = m4[~m4.rprio].groupby(["qA", "meter"]).people_vph.mean()
mo = pd.read_csv(MID / "sweep_meter.csv").groupby(["qA", "meter"]).people_vph.mean()
for q, m in ((2800, 2), (2800, 8), (3200, 2), (3200, 12)): rows.append((f"H4: people/h, q_A = {q:,}, meter {m} s", mo[(q, m)], m4[(q, m)]))
f6 = pd.DataFrame(rows, columns=["measure", "midterm", "final model"]); f6["change_pct"] = 100 * (f6["final model"] / f6.midterm - 1)
f6.round(2).to_csv(TAB / "f6_rerun_check.csv", index=False); display(f6.round(1))
KEY["H1-H4 rerun max abs change %"] = round(f6.change_pct.abs().max(), 1)
KEY["H2 rerun T=0.8 people %, TET* x"] = [round(100 * (tn.loc[0.8, "people_vph"] / tn.loc[1.0, "people_vph"] - 1), 1), round(tn.loc[0.8, "tet_per_1000vmi"] / tn.loc[1.0, "tet_per_1000vmi"], 1)]
KEY["H2 rerun T=1.5 people %"] = round(100 * (tn.loc[1.5, "people_vph"] / tn.loc[1.0, "people_vph"] - 1), 1)
""")

md(r"""
## Fig F7 — Every design tested: people delivered against conflict exposure

One point per setting (mean of seeds) at q_A = 2,800 veh/h, from the H2, H4 and lane-change/geometry sweeps. Up and to the left is better.
""")
code(r"""
pts = []
ow2 = SW["lc_oneway"].copy()
for (pr, f, v), g in ow2.groupby(["rprio", "factor", "value"]): pts.append(dict(group=f"{'priority' if pr else 'zipper'}", kind="Lane-change/geometry one-factor", label=f"{f} {v}", **g[MET].mean()))
for T, g in SW["rerun_T"].groupby("T"): pts.append(dict(group="zipper", kind="H2 time gap", label=f"T {T}", **g[MET].mean()))
h4 = SW["h4_prio"]; h4 = h4[h4.qA == 2800]
for (pr, m), g in h4.groupby(["rprio", "meter"]): pts.append(dict(group=f"{'priority' if pr else 'zipper'}", kind="H4 meter (q_B 900)", label=f"meter {m}", **g[MET].mean()))
P7 = pd.DataFrame(pts); P7.round(1).to_csv(TAB / "f7_designs.csv", index=False)
fig, ax = plt.subplots(figsize=(8.2, 4.6))
mk = {"Lane-change/geometry one-factor": "o", "H2 time gap": "^", "H4 meter (q_B 900)": "s"}; col = {"zipper": C1, "priority": C2}
for (g, k), x in P7.groupby(["group", "kind"]):
    ax.scatter(x.tet_per_1000vmi, x.people_vph, marker=mk[k], s=46, color=col[g], alpha=.85, edgecolor="white", lw=.6, label=f"{k}, {g}")
for r in P7.itertuples():
    if r.label in ("T 0.8", "T 1.5", "T 2.0", "lc off", "meter 8", "meter 4", "bsafe 6") : ax.annotate(r.label, (r.tet_per_1000vmi, r.people_vph), fontsize=7.5, color=MUTED, xytext=(4, 3), textcoords="offset points")
ax.set_xscale("symlog", linthresh=50); ax.set(xlabel="TET* (veh·s with TTC < 2 s per 1,000 veh-mi, symlog)", ylabel="people delivered (people/h)", title="Capacity versus conflict exposure, q_A = 2,800 veh/h")
ax.legend(loc="lower right", fontsize=7.2, ncol=2)
fig.tight_layout(); save(fig, "f7_tradeoff_frontier"); plt.show()
""")

md(r"""
## Fig F8 — Baseline vs controlled: nominal, changed demand and a failure

Three cases, the same seeds:
- **Baseline**: the midterm design, zipper merge and a fixed 2 s meter, no fallback.
- **Ramp priority**: main-road cars yield to the front ramp car, 2 s meter.
- **Priority + meter**: ramp priority, a 6 s meter, and the queue-flush fallback (meter drops to 2 s at 16 of 20 cars).

Conditions (q_A + q_B veh/h): low 1,800 + 300; nominal 2,800 + 600; high ramp 2,800 + 900; high main 3,600 + 600 (1 h, 3 seeds);
failure 3,000 + 300 with one lane blocked 0.5 h from t = 30 min (2 h, 8 crash positions, people counted from 30 min to the end).
""")
code(r"""
CN = ["baseline", "priority", "priority+meter"]; CL = {"baseline": MUTED, "priority": C2, "priority+meter": C1}
CLAB = {"baseline": "baseline (zipper, 2 s meter)", "priority": "ramp priority", "priority+meter": "priority + 6 s meter + queue flush"}
DN = ["low", "nominal", "high ramp", "high main"]
cd = SW["ctrl_demand"].copy(); cd["turned_pct"] = 100 * cd.ramp_turned_away_vph / cd.ramp_arrivals_vph.clip(lower=1)
g8 = agg(cd, ["demand", "case"], ["people_vph", "merged_vph", "turned_pct", "tet_per_1000vmi", "hard_per_1000vmi", "mean_trip_s"])
ci = SW["ctrl_incident"].copy(); rows = []
for c in CN:
    x = ci[ci.case == c]; base = x[x.clear_h == 0].set_index("seed"); inc = x[x.clear_h > 0]
    loss = [100 * (r.win_people / base.loc[r.seed, "win_people"] - 1) for r in inc.itertuples()]
    rows.append(dict(case=c, demand="crash", people_vph=inc.win_people_vph.mean(), people_vph_sd=inc.win_people_vph.std(),
                     nocrash_people_vph=base.win_people_vph.mean(), loss_pct=np.mean(loss), loss_pct_sd=np.std(loss, ddof=1),
                     tet_per_1000vmi=inc.tet_per_1000vmi.mean(), tet_per_1000vmi_sd=inc.tet_per_1000vmi.std(),
                     hard_per_1000vmi=inc.hard_per_1000vmi.mean(), hard_per_1000vmi_sd=inc.hard_per_1000vmi.std(),
                     turned_pct=(100 * inc.ramp_turned_away_vph / inc.ramp_arrivals_vph.clip(lower=1)).mean(), turned_pct_sd=0))
g8i = pd.DataFrame(rows)
G8 = pd.concat([g8, g8i], ignore_index=True)
bl = G8[G8.case == "baseline"].set_index("demand").people_vph
G8["people_vs_base_pct"] = [100 * (r.people_vph / bl[r.demand] - 1) for r in G8.itertuples()]
G8.round(2).to_csv(TAB / "f8_baseline_vs_controlled.csv", index=False)
display(G8[["demand", "case", "people_vph", "people_vs_base_pct", "turned_pct", "tet_per_1000vmi", "hard_per_1000vmi"]].round(1))
display(g8i.round(1))

conds = DN + ["crash"]; XL = ["low\n1,800 + 300", "nominal\n2,800 + 600", "high ramp\n2,800 + 900", "high main\n3,600 + 600", "failure: crash\n3,000 + 300, 0.5 h"]
fig, axs = plt.subplots(1, 3, figsize=(15, 4.3)); w = .26; xs = np.arange(len(conds))
for k, c in enumerate(CN):
    gg = G8[G8.case == c].set_index("demand").reindex(conds)
    axs[0].bar(xs + (k - 1) * w, gg.people_vs_base_pct.fillna(0), w, color=CL[c], label=CLAB[c])
    axs[1].bar(xs + (k - 1) * w, gg.tet_per_1000vmi, w, color=CL[c])
    axs[2].bar(xs + (k - 1) * w, gg.hard_per_1000vmi, w, color=CL[c])
    for xi, v in zip(xs + (k - 1) * w, gg.people_vs_base_pct):
        if c != "baseline": axs[0].text(xi, v + (0.3 if v >= 0 else -0.3), ("0" if abs(v) < 0.5 else f"{v:+.0f}"), ha="center", va="bottom" if v >= 0 else "top", fontsize=8)
for ax, yl, tt in zip(axs, ["people delivered vs. baseline (%)", "TET* (veh·s per 1,000 veh-mi)", "hard braking (per 1,000 veh-mi)"],
                      ["(a) Throughput gain over baseline", "(b) Conflict exposure", "(c) Hard braking"]):
    ax.set_xticks(xs, XL, fontsize=8); ax.set(ylabel=yl, title=tt); ax.axvline(3.5, color=GRID, lw=1)
axs[0].axhline(0, color=INK, lw=.8)
for xi, c in zip(xs, conds):
    t = G8[(G8.case == "baseline") & (G8.demand == c)].turned_pct
    if len(t) and t.iloc[0] > 1: axs[0].text(xi, -2.2, f"baseline turns away\n{t.iloc[0]:.0f}% of ramp", ha="center", va="top", fontsize=7.5, color=MUTED)
axs[0].set_ylim(-6, 14)
h_, l_ = axs[0].get_legend_handles_labels(); fig.legend(h_, l_, loc="lower center", ncol=3, bbox_to_anchor=(0.5, -0.05), fontsize=9)
fig.suptitle("Baseline vs controlled, same seeds (demand conditions: 1 h, 3 seeds; failure: 2 h, 8 crash positions, people counted 30–120 min)", x=0.01, ha="left", fontsize=10, color=MUTED, fontweight="normal")
fig.tight_layout(rect=(0, 0.04, 1, 1)); save(fig, "f8_baseline_vs_controlled"); plt.show()
for r in G8.itertuples(): KEY[f"F8 {r.demand} / {r.case}: people/h, vs base %, turned %, TET*, hard"] = [round(r.people_vph), round(r.people_vs_base_pct, 1), round(r.turned_pct, 1), round(r.tet_per_1000vmi), round(r.hard_per_1000vmi)]
for r in g8i.itertuples(): KEY[f"F8 crash / {r.case}: loss vs own no-crash %"] = round(r.loss_pct, 1)
""")

md("## Key numbers for the slides and the final report")
code(r"""
for k, v in KEY.items(): print(f"{k}: {v}")
pd.Series({k: str(v) for k, v in KEY.items()}).to_csv(TAB / "key_numbers_final.csv", header=["value"])
""")

nb = nbf.v4.new_notebook(); nb["cells"] = cells
nb["metadata"]["kernelspec"] = {"name": "python3", "display_name": "Python 3", "language": "python"}
out = Path(__file__).resolve().parent / "final_figures.ipynb"
nbf.write(nb, out); print("wrote", out)
