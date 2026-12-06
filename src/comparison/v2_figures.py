"""Brief 11 Part 2 charts for the final model v2, from saved results only (nothing refitted or rescored).

Run from the repo root, after final_test_v2 --final-test-v2 and v2_results:
    python -m src.comparison.v2_figures

PNG, 200 dpi, white background, colors, fonts and axis style of src/modeling/capstone3_figures.py (as
src/evidence/diagnostics.py), plain axis labels, no chart title (the slide supplies it). Our model keeps the
blue of the deck (now the final model v2), CAISO orange, same as 2 days ago aqua; every other forecast gray
and named in text. Two panels per chart where both bases are shown: potential output (EIA + curtailment,
primary) on the left, delivered output (EIA) on the right, on the same y-scale.

Writes deck/capstone3/figures/v2_*.png and the data behind each to reports/v2_*.csv:
  v2_nmae_by_model         nMAE by model, both bases (bars from zero)
  v2_actual_vs_forecast    actual potential output against forecast, final model and CAISO (hexbin, GW)
  v2_error_by_hour         mean error by Pacific hour, both bases
  v2_backup_curve          backup for today's fleet against coverage 50 to 99%, both bases
  v2_nmae_by_cloud         nMAE by day-2 cloud bucket, both bases
"""

from __future__ import annotations

import numpy as np
import pandas as pd

from src.comparison.common import BASES, CLOUD_BINS, CLOUD_LABELS
from src.comparison.final_test_v2 import FINAL, metrics_v2
from src.comparison.v2_common import HGB1, LABEL, REPORTS, load_test_v2
from src.comparison.v2_results import OUT_CURVE
from src.evidence.diagnostics import COUNTS, DPI, WHITE, fig_axes
from src.modeling.capstone3_figures import AXIS, COLOR, FIG_DIR, GRID, INK, INK2, OTHER, plt, style
from src.modeling.reserve import FLEET_MONTH, fleet_mw

COL = {FINAL: COLOR["hgb"], "caiso_published": COLOR["caiso_published"], "persistence_d2": COLOR["persistence_d2"]}
SHORT = {FINAL: "Our model v2", "caiso_published": "CAISO day-ahead", "persistence_d2": "Same as 2 days ago",
         "ridge_pot": "Straight-line model", HGB1: "Round-1 model (HGB)", "persistence_d1": "Same as yesterday*",
         "climatology": "Climatology"}
BASIS_TITLE = {"potential": "Against potential output (EIA + curtailment)", "delivered": "Against delivered output (EIA)"}
MAIN3 = [FINAL, "caiso_published", "persistence_d2"]


def save(fig, name: str, data: pd.DataFrame) -> None:
    FIG_DIR.mkdir(parents=True, exist_ok=True)
    fig.savefig(FIG_DIR / f"{name}.png", dpi=DPI, facecolor=WHITE)
    plt.close(fig)
    data = data.copy()
    if "label" not in data:
        data["label"] = [f"{LABEL}, {b} basis" for b in data["basis"]] if "basis" in data else f"{LABEL}, potential basis"
    data.to_csv(REPORTS / f"{name}.csv", index=False)
    print(f"  deck/capstone3/figures/{name}.png  (data: reports/{name}.csv, {len(data):,} rows)")


def panel_title(ax, basis: str) -> None:
    ax.text(0, 1.03, BASIS_TITLE[basis], transform=ax.transAxes, fontsize=19, color=INK, va="bottom")


def footer(fig, text: str) -> None:
    fig.text(0.02, 0.01, text, fontsize=14, color=INK2)


def nmae_by_model(s: pd.DataFrame) -> None:
    order = [FINAL, "caiso_published", HGB1, "ridge_pot", "persistence_d1", "climatology", "persistence_d2"]
    d = pd.DataFrame([dict(model=m, name=SHORT[m], basis=b, nmae_pct=round(metrics_v2(s, m, b)["nmae_pct"], 3))
                      for b in BASES for m in order])
    fig, axes = fig_axes(2, sharey=True)
    top = np.ceil(d["nmae_pct"].max() / 2) * 2 + 1
    for ax, b in zip(axes, BASES):
        style(ax, ygrid=False)
        ax.xaxis.grid(True, color=GRID, linewidth=1)
        ax.set_axisbelow(True)
        x = d[d["basis"] == b].iloc[::-1]
        y = np.arange(len(x))
        ax.barh(y, x["nmae_pct"], height=0.62, color=[COL.get(m, OTHER) for m in x["model"]], edgecolor=WHITE,
                linewidth=2)
        for yi, v in zip(y, x["nmae_pct"]):
            ax.text(v + 0.12, yi, f"{v:.2f}%", va="center", fontsize=17, color=INK)
        ax.set_yticks(y, x["name"])
        ax.set_xlim(0, top)
        ax.set_xlabel("nMAE (% of installed solar)")
        panel_title(ax, b)
    fig.subplots_adjust(left=0.2, right=0.97, top=0.9, bottom=0.15, wspace=0.12)
    footer(fig, f"{len(s):,} daylight test hours, Pacific dates 2026-04-10 to 2026-10-17. Same as 2 days ago is the "
           "delivered-output guess on both sides. *Breaks the 10 a.m. rule; shown for comparison.\nRound-1 model from its "
           "saved round-1 predictions. Installed solar: EIA 860M monthly nameplate, all CISO.")
    save(fig, "v2_nmae_by_model", d)


def actual_vs_forecast(s: pd.DataFrame) -> None:
    fig, axes = fig_axes(2, sharex=True, sharey=True)
    fig.subplots_adjust(top=0.95, bottom=0.13, left=0.07, right=0.87, wspace=0.12)
    top = np.ceil(max(s[["actual_adjusted", FINAL, "caiso_published"]].max()) / 1000 / 5) * 5
    hb = None
    for ax, m in zip(axes, [FINAL, "caiso_published"]):
        style(ax, ygrid=False)
        hb = ax.hexbin(s[m] / 1000, s["actual_adjusted"] / 1000, gridsize=34, extent=(0, top, 0, top), cmap=COUNTS,
                       mincnt=1, linewidths=0.2, edgecolors=WHITE)
        ax.plot([0, top], [0, top], color=INK, linewidth=2, linestyle="--")
        ax.text(top * 0.30, top * 0.36, "forecast = actual", ha="center", va="center", fontsize=16, color=INK2,
                rotation=45, rotation_mode="anchor")
        r = metrics_v2(s, m, "potential")
        ax.text(0.03, 0.97, f"{SHORT[m]}\nnMAE {r['nmae_pct']:.2f}%, bias {r['bias_mw']:+,.0f} MW",
                transform=ax.transAxes, va="top", fontsize=19, color=INK)
        ax.set_xlabel("Forecast (GW)")
        ax.set_xlim(0, top), ax.set_ylim(0, top), ax.set_aspect("equal")
    axes[0].set_ylabel("Potential output, EIA + curtailment (GW)")
    cb = fig.colorbar(hb, cax=fig.add_axes([0.905, 0.22, 0.014, 0.6]))
    cb.set_label("Hours in each cell", color=INK2, labelpad=18)
    cb.outline.set_edgecolor(AXIS)
    footer(fig, f"{len(s):,} daylight test hours, Pacific dates 2026-04-10 to 2026-10-17, potential basis. Below the "
           "line: forecast too high.")
    save(fig, "v2_actual_vs_forecast",
         s[["local_start", "actual", "actual_adjusted", "capacity_mw", "curt_mwh", FINAL, "caiso_published"]].reset_index())


def error_by_hour(s: pd.DataFrame) -> None:
    hour = s["local_start"].dt.hour
    rows = []
    for h, g in s.groupby(hour):
        for m in MAIN3:
            for b in BASES:
                r = metrics_v2(g, m, b)
                rows.append(dict(hour=h, model=m, basis=b, hours=len(g), nmae_pct=round(r["nmae_pct"], 4),
                                 mean_error_mw=round(r["bias_mw"], 1)))
    d = pd.DataFrame(rows)
    fig, axes = fig_axes(2, sharex=True, sharey=True)
    for ax, b in zip(axes, BASES):
        style(ax)
        for m in MAIN3:
            x = d[(d["model"] == m) & (d["basis"] == b)]
            ax.plot(x["hour"], x["mean_error_mw"] / 1000, color=COL[m], linewidth=3, marker="o", markersize=8,
                    markeredgecolor=WHITE, markeredgewidth=2, label=SHORT[m])
        ax.axhline(0, color=INK2, linewidth=1.5)
        ax.set_xticks(range(6, 20, 2))
        ax.set_xlim(5.5, 19.5)
        ax.set_xlabel("Pacific hour of day (hour starting)")
        panel_title(ax, b)
    axes[0].set_ylabel("Mean error, forecast minus actual (GW)")
    h0, l0 = axes[0].get_legend_handles_labels()
    fig.legend(h0, l0, frameon=False, loc="upper center", ncol=3, bbox_to_anchor=(0.5, 1.0))
    fig.subplots_adjust(wspace=0.1, bottom=0.14, top=0.86)
    footer(fig, f"{len(s):,} daylight test hours. Above zero: forecast too high. nMAE by hour is in the data file.")
    save(fig, "v2_error_by_hour", d)


def backup_curve(s: pd.DataFrame) -> None:
    d = pd.read_csv(OUT_CURVE)
    fleet = fleet_mw()
    fig, axes = fig_axes(2, sharey=True)
    for ax, b in zip(axes, BASES):
        style(ax)
        ax.xaxis.grid(True, color=GRID, linewidth=1)
        for m in MAIN3:
            x = d[(d["model"] == m) & (d["basis"] == b)]
            ax.plot(x["coverage_pct"], x["mw_today_fleet"] / 1000, color=COL[m], linewidth=3, label=SHORT[m])
        p95 = d[(d["model"] == FINAL) & (d["basis"] == b) & (d["coverage_pct"] == 95)]["mw_today_fleet"].iloc[0]
        ax.plot(95, p95 / 1000, "o", color=COL[FINAL], markersize=10, markeredgecolor=WHITE, markeredgewidth=2, zorder=5)
        ax.annotate(f"Our model v2 at 95%: {p95:,.0f} MW", (95, p95 / 1000), xytext=(-20, 40), textcoords="offset points",
                    ha="right", fontsize=16, color=INK, arrowprops=dict(arrowstyle="-", color=INK2))
        ax.axvline(95, color=INK2, linewidth=1.2, linestyle="--")
        ax.set_xlim(50, 99.5)
        ax.set_ylim(bottom=0)
        ax.set_xlabel("Share of daylight hours covered (%)")
        panel_title(ax, b)
    axes[0].set_ylabel("Backup needed for today's fleet (GW)")
    h0, l0 = axes[0].get_legend_handles_labels()
    fig.legend(h0, l0, frameon=False, loc="upper center", ncol=3, bbox_to_anchor=(0.5, 1.0))
    fig.subplots_adjust(wspace=0.08, bottom=0.17, top=0.86)
    footer(fig, f"Backup = the overshoot (forecast above actual) not exceeded in that share of the {len(s):,} daylight "
           f"test hours, as a share of capacity,\ntimes EIA 860M nameplate {FLEET_MONTH}, all CISO ({fleet:,.0f} MW). "
           "Same as 2 days ago is the delivered-output guess on both sides. reports/reserve_test_v2.csv")
    save(fig, "v2_backup_curve", d[d["model"].isin(MAIN3)])


def nmae_by_cloud(s: pd.DataFrame) -> None:
    cloud = pd.cut(s["cloud_cover_previous_day2"], CLOUD_BINS, labels=CLOUD_LABELS).astype(str)
    rows = []
    for c in CLOUD_LABELS:
        g = s[cloud == c]
        for m in MAIN3:
            for b in BASES:
                rows.append(dict(cloud_d2=c, model=m, basis=b, hours=len(g),
                                 nmae_pct=round(metrics_v2(g, m, b)["nmae_pct"], 4)))
    d = pd.DataFrame(rows)
    fig, axes = fig_axes(2, sharey=True)
    wbar = 0.26
    for ax, b in zip(axes, BASES):
        style(ax)
        x0 = np.arange(len(CLOUD_LABELS))
        for i, m in enumerate(MAIN3):
            v = d[(d["model"] == m) & (d["basis"] == b)].set_index("cloud_d2").loc[CLOUD_LABELS, "nmae_pct"]
            ax.bar(x0 + (i - 1) * wbar, v, width=wbar, color=COL[m], edgecolor=WHITE, linewidth=2, label=SHORT[m])
        n = d[(d["model"] == FINAL) & (d["basis"] == b)].set_index("cloud_d2").loc[CLOUD_LABELS, "hours"]
        ax.set_xticks(x0, [f"{c}%\n({h:,} h)" for c, h in zip(CLOUD_LABELS, n)])
        ax.set_xlabel("Day-2 forecast cloud cover")
        ax.set_ylim(bottom=0)
        panel_title(ax, b)
    axes[0].set_ylabel("nMAE (% of installed solar)")
    h0, l0 = axes[0].get_legend_handles_labels()
    fig.legend(h0, l0, frameon=False, loc="upper center", ncol=3, bbox_to_anchor=(0.5, 1.0))
    fig.subplots_adjust(wspace=0.08, bottom=0.2, top=0.86)
    footer(fig, f"{len(s):,} daylight test hours; capacity-weighted day-2 cloud cover of the 39 weather points. "
           "Same as 2 days ago is the delivered-output guess on both sides.")
    save(fig, "v2_nmae_by_cloud", d)


def main() -> None:
    print(f"Brief 11 Part 2 charts ({LABEL}), saved predictions only\n")
    s = load_test_v2()
    nmae_by_model(s)
    actual_vs_forecast(s)
    error_by_hour(s)
    backup_curve(s)
    nmae_by_cloud(s)


if __name__ == "__main__":
    main()
