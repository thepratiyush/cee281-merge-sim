"""Final report figures and summary tables (CEE C281, Fall 2026).

Builds every main-text figure (Fig. 2-6) and the result tables from cached sweep CSVs.
Nothing is simulated here, so it runs in seconds:

    python reports/final_report/report_figures.py

Inputs:  reports/midterm/tables/*.csv, reports/final/tables/*.csv,
         reports/final_report/tables/sweep_ctrl_demand_10seeds.csv (from uncertainty_sweeps.py)
Outputs: reports/final_report/figures/*.png|pdf, reports/final_report/tables/*.csv
"""
from __future__ import annotations

from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from scipy import stats

HERE = Path(__file__).resolve().parent
MID = HERE.parents[0] / "midterm" / "tables"
FIN = HERE.parents[0] / "final" / "tables"
OUT_F = HERE / "figures"; OUT_F.mkdir(exist_ok=True)
OUT_T = HERE / "tables"; OUT_T.mkdir(exist_ok=True)

# Colors: fixed categorical order (blue, orange, aqua); text and axes stay gray/black.
C1, C2, C3 = "#257de0", "#f47230", "#00b894"
INK, INK2, GRID = "#191919", "#666666", "#e6e6e6"
TARGET = "#191919"   # hypothesis threshold lines (dashed)

plt.rcParams.update({
    "font.family": "DejaVu Sans", "font.size": 8, "axes.titlesize": 8.5, "axes.titleweight": "bold",
    "axes.labelsize": 8, "axes.edgecolor": INK2, "axes.labelcolor": INK, "xtick.color": INK2, "ytick.color": INK2,
    "axes.spines.top": False, "axes.spines.right": False, "axes.grid": True, "grid.color": GRID, "grid.linewidth": 0.6,
    "axes.axisbelow": True, "legend.frameon": False, "legend.fontsize": 7, "lines.linewidth": 2, "lines.markersize": 5,
    "savefig.dpi": 300, "savefig.bbox": "tight", "figure.dpi": 110,
})


def save(fig, name):
    for ext in ("png", "pdf"):
        fig.savefig(OUT_F / f"{name}.{ext}")
    plt.close(fig)


def target(ax, y, text, xpos=0.02, va="bottom", horiz=True):
    if horiz:
        ax.axhline(y, color=TARGET, ls="--", lw=0.9)
        ax.annotate(text, (xpos, y), xycoords=("axes fraction", "data"), fontsize=6.5, color=INK, va=va,
                    xytext=(0, 2 if va == "bottom" else -2), textcoords="offset points")


def mean_sd(df, by, cols):
    g = df.groupby(by)[cols]
    m, s = g.mean(), g.std()
    return m, s


# ---------------------------------------------------------------- Fig. 2  H1 capacity (midterm runs, as in the final presentation)
def fig_h1():
    thr = pd.read_csv(MID / "fig03_h1_h2_sweeps.csv")
    thr = thr[thr["T"] == 1.0]
    m, s = mean_sd(thr, "qB", ["unserved_pct"])
    pl = pd.read_csv(MID / "fig04_h1_plateau.csv")

    fig, ax = plt.subplots(1, 2, figsize=(6.6, 2.4))
    a = ax[0]
    a.axvspan(600, 750, color=C1, alpha=0.10, lw=0, label="measured threshold (600-750)")
    a.errorbar(m.index, m.unserved_pct, yerr=s.unserved_pct, color=C1, marker="o", capsize=2, label="simulated")
    a.axvline(665, color=TARGET, ls="--", lw=0.9, label="predicted q_B* = 665")
    a.axhline(5, color=INK2, ls=":", lw=0.9, label="5% = capacity reached")
    a.set(xlabel="ramp demand q_B (veh/h)", ylabel="demand not served at D (%)", title="(a) Saturation threshold")
    a.set_xlim(0, 1260)
    a.legend(loc="upper left", fontsize=5.8, frameon=True, framealpha=1, edgecolor="none")
    b = ax[1]
    b.errorbar(pl.offered, pl.people_vph, yerr=pl.people_vph_sd, color=C1, marker="o", capsize=2, label="simulated")
    xs = np.array([pl.offered.min(), 4700])
    b.plot(xs, xs * 1.5, color=INK2, lw=0.8, ls=":", label="all demand served")
    cap = 3729 * 1.5
    b.axhline(cap, color=TARGET, ls="--", lw=0.9, label="IDM two-lane capacity")
    b.axhline(0.85 * cap, color=C2, ls="--", lw=0.9, label="H1 threshold (85%)")
    b.set(xlabel="offered load q_A + q_B (veh/h)", ylabel="people delivered (people/h)",
          title="(b) Plateau at 4,935 people/h (88%)", ylim=(1500, 6400), xlim=(1200, 4800))
    b.legend(loc="lower right", fontsize=6)
    fig.tight_layout(w_pad=2)
    save(fig, "fig2_h1_capacity")


# ---------------------------------------------------------------- Fig. 3  H2 time gap + H5 speed limit
def fig_h2_h5():
    h2 = pd.read_csv(MID / "fig06_h2_time_gap.csv").set_index("T")   # same runs as the final presentation
    base = h2.loc[1.0]
    h5 = pd.read_csv(FIN / "f1_h5_speed.csv").set_index("v")

    fig, ax = plt.subplots(1, 4, figsize=(7.2, 2.45))
    a = ax[0]
    a.errorbar(h2.index, h2.people_vph, yerr=h2.people_vph_sd, color=C1, marker="o", capsize=2, label="simulated")
    a.plot([0.8], [base.people_vph * 1.2], marker="x", color=TARGET, ls="none", ms=6, label="H2 target at 0.8 s (+20%)")
    for T, v in h2.people_vph.items():
        if T != 1.0:
            a.annotate(f"{(v / base.people_vph - 1) * 100:+.0f}%", (T, v), xytext=(5, 2), textcoords="offset points", fontsize=6.5)
    a.set(xlabel="time gap T (s)", ylabel="people delivered (people/h)", title="(a) H2: people moved",
          xlim=(0.7, 2.25), ylim=(3100, 5500))
    a.annotate("H2 target (+20%)", (0.8, base.people_vph * 1.2), xytext=(7, -3), textcoords="offset points", fontsize=6.3)
    b = ax[1]
    b.plot(h2.index, h2.hard_per_1000vmi, color=C1, marker="s", label="hard braking")
    b.plot(h2.index[h2.tet_per_1000vmi > 0], h2.tet_per_1000vmi[h2.tet_per_1000vmi > 0], color=C2, marker="o", label="TET*")
    b.set_yscale("log")
    b.annotate("11.9x", (0.8, h2.tet_per_1000vmi.loc[0.8]), xytext=(6, -3), textcoords="offset points", fontsize=6.5)
    b.annotate("2.8x", (0.8, h2.hard_per_1000vmi.loc[0.8]), xytext=(-4, -10), ha="right", textcoords="offset points", fontsize=6.5)
    b.set(xlabel="time gap T (s)", ylabel="per 1,000 veh-mi (log)", title="(b) H2: safety cost", xlim=(0.7, 2.25), ylim=(80, 6000))
    b.legend(loc="upper right", fontsize=5.8)
    c = ax[2]
    v = h5.index.astype(int).astype(str)
    xs = np.arange(len(v))
    c.bar(xs - 0.18, h5.cap_gain_pct, 0.34, color=INK2, alpha=0.45, label="IDM theory")
    c.bar(xs + 0.18, h5.people_gain_pct, 0.34, color=C1, label="simulated")
    c.axhline(27, color=TARGET, ls="--", lw=0.9, label="H5 target (+27%)")
    c.set_xticks(xs, v)
    c.set(xlabel="mean desired speed (mph)", ylabel="people vs. 35 mph (%)", title="(c) H5: people moved", ylim=(0, 42))
    c.legend(loc="upper left", fontsize=5.8)
    d = ax[3]
    d.plot(v, h5.fatal_x_posted, color=C2, marker="o", label="fatal, posted speed")
    d.plot(v, h5.fatal_x_trip, color=C2, marker="o", ls="--", label="fatal, trip speed")
    d.plot(v, h5.injury_x_trip, color=C1, marker="s", ls="--", label="injury, trip speed")
    d.axhline(4, color=TARGET, ls=":", lw=0.9, label="H5 target (4x)")
    d.set_yscale("log")
    d.set(xlabel="mean desired speed (mph)", ylabel="risk vs. 35 mph (log)", title="(d) H5: Power Model risk", ylim=(0.8, 200))
    d.legend(loc="upper left", fontsize=5.6)
    fig.tight_layout(w_pad=1.0)
    save(fig, "fig3_h2_h5_tradeoffs")


# ---------------------------------------------------------------- Fig. 4  H4 metering: zipper (midterm sweep, as presented) vs ramp priority
def fig_h4():
    z = pd.read_csv(MID / "fig08_h4_meter.csv")                  # zipper, 2-20 s, the runs quoted in the final presentation
    pr = pd.read_csv(FIN / "f4_h4_meter_priority.csv"); pr = pr[pr.rprio == True]  # noqa: E712  ramp priority, final model
    fig, ax = plt.subplots(1, 2, figsize=(6.6, 2.45))
    for q, ls in ((2800, "-"), (3200, "--")):
        zz = z[z.qA == q]; pp = pr[pr.qA == q]
        b0 = zz[zz.meter == 2].people_vph.iloc[0]
        ax[0].plot(zz.meter, (zz.people_vph / b0 - 1) * 100, color=C1, ls=ls, marker="o", label=f"zipper, q_A {q:,}")
        ax[0].plot(pp.meter, (pp.people_vph / b0 - 1) * 100, color=C2, ls=ls, marker="s", label=f"ramp priority, q_A {q:,}")
        ax[1].plot(zz.meter, zz.turned_pct, color=C1, ls=ls, marker="o", label=f"zipper, q_A {q:,}")
        ax[1].plot(pp.meter, pp.turned_pct, color=C2, ls=ls, marker="s", label=f"ramp priority, q_A {q:,}")
    ax[0].axhline(5, color=TARGET, ls="--", lw=0.9, label="H4 target (+5%)")
    ax[0].set(xlabel="meter wait (s per car)", ylabel="people vs. zipper at 2 s (%)", title="(a) People moved",
              xticks=[2, 4, 6, 8, 12, 20], ylim=(-2, 22))
    ax[1].set(xlabel="meter wait (s per car)", ylabel="ramp arrivals turned away (%)", title="(b) Ramp drivers turned away",
              xticks=[2, 4, 6, 8, 12, 20], ylim=(-2, 90))
    h, l = ax[0].get_legend_handles_labels()
    fig.legend(h, l, loc="lower center", ncol=5, fontsize=6, bbox_to_anchor=(0.5, -0.02))
    fig.tight_layout(w_pad=2, rect=(0, 0.08, 1, 1))
    save(fig, "fig4_h4_metering")


# ---------------------------------------------------------------- Fig. 5  H6 incidents
def _series(df):
    return {(r.clear_h, r.seed): np.array([float(x) for x in r.exit_series.split(";")]) for r in df.itertuples()}


def fig_h6():
    lo = pd.read_csv(FIN / "f5_h7_qA2000.csv"); hi = pd.read_csv(FIN / "f5_h7_qA3000.csv")
    fig, ax = plt.subplots(1, 2, figsize=(6.6, 2.35), gridspec_kw=dict(width_ratios=[1, 1.25]))
    a = ax[0]
    durs = [0.25, 0.5, 1.0]; xs = np.arange(3)
    l = lo.set_index("clear_h").reindex(durs); h = hi.set_index("clear_h").reindex(durs)
    a.bar(xs - 0.18, l.loss_pct, 0.34, yerr=l.loss_pct_sd, color=C1, capsize=2, label="q_A 2,000 (below one lane)")
    a.bar(xs + 0.18, h.loss_pct, 0.34, yerr=h.loss_pct_sd, color=C2, capsize=2, label="q_A 3,000 (above one lane)")
    for x, v in zip(xs + 0.18, h.loss_pct):
        if not np.isnan(v):
            a.annotate(f"{v:.1f}%", (x + 0.19, v), ha="left", va="center", xytext=(2, 0), textcoords="offset points", fontsize=6.5)
    target(a, -50, "H6 target -50%", va="top")
    a.set_xticks(xs, ["0.25 h", "0.5 h", "1 h"])
    a.set(xlabel="one lane blocked for", ylabel="people delivered vs. no crash (%)\n(t = 30-120 min)",
          title="(a) Loss depends on demand", ylim=(-58, 3))
    a.legend(loc="center left", bbox_to_anchor=(0, 0.33), fontsize=6)
    b = ax[1]
    for f, q, col in (("sweep_h7_incident.csv", 2000, C1), ("sweep_h7_high.csv", 3000, C2)):
        S = _series(pd.read_csv(FIN / f))
        n = len(next(iter(S.values()))); t = np.arange(1, n + 1) * 30 / 60
        deficit = np.mean([S[(0.0, s)] - S[(1.0, s)] for s in range(1, 9)], axis=0)
        b.plot(t, deficit, color=col, label=f"simulated, q_A {q:,}")
        cap1 = 1865
        tt = np.linspace(30, 90, 100)
        # D/D/1 bounds: crash upstream of the merge -> (q_A - c_lane) t; downstream -> (q_A + q_B - c_lane) t
        b.fill_between(tt, max(q - cap1, 0) * (tt - 30) / 60, (q + 300 - cap1) * (tt - 30) / 60, color=col, alpha=0.18, lw=0,
                       label=f"D/D/1 range, q_A {q:,}")
    b.axvspan(30, 90, color=INK2, alpha=0.08, lw=0)
    b.set(xlabel="time (min)", ylabel="vehicles behind schedule at exit", title="(b) 1 h blockage: queue vs. D/D/1", xlim=(0, 120))
    b.legend(fontsize=6, loc="upper left")
    fig.tight_layout(w_pad=2)
    save(fig, "fig5_h6_incidents")


# ---------------------------------------------------------------- Fig. 6  controller comparison (CEE 281), 10 seeds
def ctrl_stats():
    f = OUT_T / "sweep_ctrl_demand_10seeds.csv"
    d = pd.read_csv(f)
    order_d = ["low", "nominal", "high ramp", "high main"]
    rows = []
    for dem in order_d:
        b = d[(d.demand == dem) & (d.case == "baseline")].set_index("seed")
        for case in ["baseline", "priority", "priority+meter"]:
            c = d[(d.demand == dem) & (d.case == case)].set_index("seed")
            n = len(c)
            r = dict(demand=dem, case=case, n_seeds=n)
            for col in ["people_vph", "hard_per_1000vmi", "tet_per_1000vmi", "ramp_turned_away_vph", "mean_trip_s"]:
                r[col] = c[col].mean(); r[col + "_sd"] = c[col].std()
            r["turned_pct"] = 100 * (c.ramp_turned_away_vph / c.ramp_arrivals_vph).mean()
            diff = (c.people_vph - b.people_vph) / b.people_vph * 100
            hb = (c.hard_per_1000vmi / b.hard_per_1000vmi)
            tcrit = stats.t.ppf(0.975, n - 1)
            r["people_vs_base_pct"] = diff.mean()
            r["people_vs_base_ci95"] = tcrit * diff.std() / np.sqrt(n) if case != "baseline" else 0
            r["hard_ratio"] = hb.mean()
            r["hard_ratio_ci95"] = tcrit * hb.std() / np.sqrt(n) if case != "baseline" else 0
            r["p_people_paired"] = stats.ttest_rel(c.people_vph, b.people_vph).pvalue if case != "baseline" else np.nan
            rows.append(r)
    out = pd.DataFrame(rows)
    out.round(3).to_csv(OUT_T / "table_controller_comparison_10seeds.csv", index=False)
    return out


def fig_ctrl():
    s = ctrl_stats()
    dem = ["low", "nominal", "high ramp", "high main"]
    short = ["low", "nominal", "high\nramp", "high\nmain", "crash*"]
    crash = pd.read_csv(FIN / "f8_baseline_vs_controlled.csv"); crash = crash[crash.demand == "crash"].set_index("case")
    fig, ax = plt.subplots(1, 3, figsize=(7.0, 2.35))
    xs = np.arange(len(short))
    for i, (case, col) in enumerate((("priority", C2), ("priority+meter", C3))):
        g = s[s.case == case].set_index("demand").reindex(dem)
        off = (i - 0.5) * 0.36
        y = list(g.people_vs_base_pct) + [crash.loc[case, "people_vs_base_pct"]]
        ax[0].bar(xs + off, y, 0.34, color=col, label=case)
        ax[0].errorbar(xs[:4] + off, y[:4], yerr=g.people_vs_base_ci95, fmt="none", ecolor=INK, capsize=2, lw=0.9)
        h = list(g.hard_ratio) + [crash.loc[case, "hard_per_1000vmi"] / crash.loc["baseline", "hard_per_1000vmi"]]
        ax[1].bar(xs + off, h, 0.34, color=col, label=case)
        ax[1].errorbar(xs[:4] + off, h[:4], yerr=g.hard_ratio_ci95, fmt="none", ecolor=INK, capsize=2, lw=0.9)
    ax[0].axhline(0, color=INK2, lw=0.8)
    ax[0].axhline(5, color=TARGET, ls="--", lw=0.9, label="design target (+5%)")
    ax[0].set_xticks(xs, short, fontsize=6.5)
    ax[0].set(ylabel="people vs. baseline (%)", title="(a) People moved", ylim=(-3, 19))
    ax[0].legend(fontsize=6, loc="upper left")
    ax[1].axhline(1, color=INK2, lw=0.8)
    ax[1].set_xticks(xs, short, fontsize=6.5)
    ax[1].set(ylabel="hard braking / baseline", title="(b) Hard braking")
    c = ax[2]
    for i, (case, col) in enumerate((("baseline", C1), ("priority", C2), ("priority+meter", C3))):
        g = s[s.case == case].set_index("demand").reindex(dem)
        c.bar(np.arange(4) + (i - 1) * 0.27, g.tet_per_1000vmi, 0.25, color=col, label=case,
              yerr=g.tet_per_1000vmi_sd, capsize=1.5, error_kw=dict(lw=0.8, ecolor=INK))
    c.set_xticks(np.arange(4), short[:4], fontsize=6.5)
    c.set(ylabel="TET* (s per 1,000 veh-mi)", title="(c) Conflict exposure", ylim=(0, 330))
    c.legend(fontsize=6, loc="upper left")
    fig.tight_layout(w_pad=1.2)
    save(fig, "fig6_controller_comparison")
    return s


if __name__ == "__main__":
    fig_h1(); fig_h2_h5(); fig_h4(); fig_h6()
    if (OUT_T / "sweep_ctrl_demand_10seeds.csv").exists():
        print(fig_ctrl().round(2).to_string())
    print("figures in", OUT_F)
