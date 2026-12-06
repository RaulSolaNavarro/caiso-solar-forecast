"""Task A (Brief 10): is the potential target usable? Training and validation fit rows only.

Run from the repo root:
    python -m src.comparison.target_check

Fit rows (D16, D17): daylight, EIA present, wx_gap False, eia_deep_night_flag False, on the 763 Pacific
dates 2024-03-08 to 2026-04-09 used by the folds and the frozen model (9,187 rows; the 3 fit rows on
2024-03-07 belong to no fold and are left out).

Reports: fit rows with curt_mwh blank (dropped from potential-target training, D22 clock-change hours);
the share of hours with curt_mwh above 0 and above 1% of capacity_mw; the distribution of cf_pot and the
share above 1; the correlation of cf_pot and of cf with clearsky_ghi / max(clearsky_ghi), by month.

Stops (exit code 1) if more than 0.5% of hours have cf_pot above 1, or cf_pot is below cf in any hour by
more than rounding (1e-9 of capacity). Writes reports/model_comparison_target_check.csv.
"""

from __future__ import annotations

import time

import pandas as pd

from src.comparison.common import CURT_SHARE, REPORTS, load_all

OUT_CSV = REPORTS / "model_comparison_target_check.csv"
FIRST_DAY = pd.Timestamp("2024-03-08")
MAX_SHARE_ABOVE_1 = 0.005
ROUNDING = 1e-9
LABEL = "validation round, target check (training and validation fit rows)"


def main() -> None:
    t0 = time.time()
    print("TASK A, VALIDATION ONLY, TEST LOCKED: is the potential target usable?\n")
    _, feat, _, _ = load_all()
    day = feat["local_start"].dt.tz_localize(None).dt.normalize()
    fit = feat[feat["fit_row"] & (day >= FIRST_DAY)].copy()
    n = len(fit)
    rows = []

    def add(section, group, metric, value, hours):
        rows.append(dict(section=section, group=group, metric=metric, value=round(float(value), 6), hours=int(hours),
                         label=LABEL))

    null = fit["curt_mwh"].isna()
    add("rows", "all", "fit_rows", n, n)
    add("rows", "all", "curt_mwh_null_rows", null.sum(), n)
    nulldays = sorted(fit.loc[null, "local_start"].dt.strftime("%Y-%m-%d").unique())
    pot = fit[~null]
    m = len(pot)
    add("rows", "all", "potential_target_fit_rows", m, n)

    above0 = pot["curt_mwh"] > 0
    above1 = pot["curt_mwh"] > CURT_SHARE * pot["capacity_mw"]
    add("curtailment", "all", "share_curt_above_0_pct", above0.mean() * 100, m)
    add("curtailment", "all", "share_curt_above_1pct_of_capacity_pct", above1.mean() * 100, m)
    add("curtailment", "all", "curt_share_of_potential_pct", pot["curt_mwh"].sum() / (pot["eia_mw"] + pot["curt_mwh"]).sum() * 100, m)

    q = pot["cf_pot"].quantile([0, 0.5, 0.99, 1.0])
    for name, v in zip(["min", "median", "p99", "max"], q.values):
        add("cf_pot_distribution", "all", f"cf_pot_{name}", v, m)
    for name, v in zip(["min", "median", "p99", "max"], pot["cf"].quantile([0, 0.5, 0.99, 1.0]).values):
        add("cf_distribution", "all", f"cf_{name}", v, m)
    share_above_1 = (pot["cf_pot"] > 1).mean()
    add("cf_pot_distribution", "all", "share_cf_pot_above_1_pct", share_above_1 * 100, m)
    add("cf_distribution", "all", "share_cf_above_1_pct", (pot["cf"] > 1).mean() * 100, m)
    diff = pot["cf_pot"] - pot["cf"]
    below = diff < -ROUNDING
    add("cf_pot_vs_cf", "all", "hours_cf_pot_below_cf", below.sum(), m)
    add("cf_pot_vs_cf", "all", "min_cf_pot_minus_cf", diff.min(), m)

    cs = pot["clearsky_ghi"] / pot["clearsky_ghi"].max()
    month = pot["local_start"].dt.strftime("%Y-%m")
    corr_rows = [("all", pot["cf_pot"].corr(cs), pot["cf"].corr(cs), m)]
    for mo, g in pot.groupby(month):
        c = cs[g.index]
        corr_rows.append((mo, g["cf_pot"].corr(c), g["cf"].corr(c), len(g)))
    for mo, cp, cd, h in corr_rows:
        add("corr_with_clearsky", mo, "corr_cf_pot", cp, h)
        add("corr_with_clearsky", mo, "corr_cf", cd, h)
        cm = pot["curt_mwh"][month == mo] if mo != "all" else pot["curt_mwh"]
        em = pot["eia_mw"][month == mo] if mo != "all" else pot["eia_mw"]
        add("corr_with_clearsky", mo, "curt_share_of_potential_pct", cm.sum() / (em.sum() + cm.sum()) * 100, h)

    out = pd.DataFrame(rows)
    REPORTS.mkdir(parents=True, exist_ok=True)
    out.to_csv(OUT_CSV, index=False)

    get = lambda metric: out[(out["metric"] == metric) & (out["group"] == "all")]["value"].iloc[0]
    print(f"Fit rows on the 763 training and validation days: {n:,}")
    print(f"  curt_mwh blank (D22 clock-change hours, dropped from potential-target training): {int(null.sum())} "
          f"rows on {len(nulldays)} days: {', '.join(nulldays)}")
    print(f"  potential-target fit rows: {m:,}")
    print(f"Curtailment on those {m:,} hours: curt_mwh above 0 in {get('share_curt_above_0_pct'):.1f}%, above 1% of "
          f"capacity_mw in {get('share_curt_above_1pct_of_capacity_pct'):.1f}%; curtailment is "
          f"{get('curt_share_of_potential_pct'):.1f}% of potential output")
    print(f"cf_pot: min {get('cf_pot_min'):.4f}, median {get('cf_pot_median'):.4f}, P99 {get('cf_pot_p99'):.4f}, "
          f"max {get('cf_pot_max'):.4f}; above 1 in {get('share_cf_pot_above_1_pct'):.3f}% of hours "
          f"(cf: median {get('cf_median'):.4f}, P99 {get('cf_p99'):.4f}, max {get('cf_max'):.4f})")
    print(f"cf_pot below cf by more than rounding: {int(below.sum())} hours (smallest cf_pot - cf = {diff.min():.6f})")
    print("\nCorrelation with clearsky_ghi / max(clearsky_ghi), by month (curtailment share of potential output):")
    print(f"  {'month':<8} {'hours':>6} {'cf_pot':>8} {'cf':>8} {'cf_pot-cf':>10} {'curt %':>7}")
    for mo, cp, cd, h in corr_rows:
        cm = out[(out["group"] == mo) & (out["metric"] == "curt_share_of_potential_pct")]["value"].iloc[0]
        print(f"  {mo:<8} {h:>6,} {cp:>8.3f} {cd:>8.3f} {cp - cd:>+10.3f} {cm:>7.1f}")
    print(f"\nwritten: {OUT_CSV.relative_to(REPORTS.parent).as_posix()} ({len(out)} rows); runtime {time.time() - t0:.0f} s")

    stops = []
    if share_above_1 > MAX_SHARE_ABOVE_1:
        stops.append(f"cf_pot above 1 in {share_above_1:.3%} of hours (limit 0.5%)")
    if below.any():
        stops.append(f"cf_pot below cf in {int(below.sum())} hours")
    if stops:
        print("\nSTOP (Brief 10, Task A): " + "; ".join(stops))
        raise SystemExit(1)
    print("\nTask A stop conditions: none triggered.")


if __name__ == "__main__":
    main()
