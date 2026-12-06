"""Brief 11 Part 2: test table, bias, backup power and bootstrap for the final model v2 (saved predictions only).

Run from the repo root, after final_test_v2 --final-test-v2 has run once:
    python -m src.comparison.v2_results

Every number is "round 2, final model v2" with its basis: potential (actual = eia_mw + curt_mwh, primary) or
delivered (actual = eia_mw). Persistence D-2 is the delivered-output guess on both bases. The round-1 HGB is
read from its saved round-1 predictions (descriptive). Nothing is refitted or rescored on test beyond these
saved forecasts.

Writes:
  reports/v2_test_table.csv     pooled metrics and nMAE by season, every model, both bases
  reports/v2_bias.csv           mean error (MW), nMAE and share of hours too high, by Pacific hour and month
  reports/reserve_test_v2.csv   backup MW at 90, 95, 99% coverage, overall and by season, both bases, for the
                                final model, persistence D-2 and CAISO (as reserve.py), plus the dollar size
  reports/v2_backup_curve.csv   the same from 50 to 99% in steps of 1
  reports/v2_bootstrap.csv      day-block bootstrap (10,000 draws, seed 0; single days and 7-day blocks)

Checks: the saved predictions reproduce final_results_test_v2.csv and the round-1 HGB score; the delivered-basis
backup values for CAISO and persistence D-2 equal reports/reserve_test.csv.
"""

from __future__ import annotations

import numpy as np
import pandas as pd

from src.comparison.common import BASES, CURT_SHARE
from src.comparison.final_test_v2 import FINAL, TARGET_FACTOR, metrics_v2
from src.comparison.v2_common import HGB1, LABEL, NAMES, REPORTS, TABLE_MODELS, check_against_saved, lab, load_test_v2
from src.evidence.bootstrap import N_DRAWS, SEED, block_weights, draw_weights, interval
from src.modeling.reserve import (FLEET_MONTH, MUSD_PER_POINT, OUT_CSV as RESERVE_V1, QUANTILES, SEASON as R_SEASON,
                                  TWH_PER_POINT, USD_PER_MWH, fleet_mw)

OUT_TABLE = REPORTS / "v2_test_table.csv"
OUT_BIAS = REPORTS / "v2_bias.csv"
OUT_RESERVE = REPORTS / "reserve_test_v2.csv"
OUT_CURVE = REPORTS / "v2_backup_curve.csv"
OUT_BOOT = REPORTS / "v2_bootstrap.csv"
RESERVE_MODELS = [FINAL, "persistence_d2", "caiso_published"]
BIAS_MODELS = [FINAL, "caiso_published", "persistence_d2", HGB1]
BOOT_MODELS = [FINAL, "caiso_published", "persistence_d2", "ridge_pot", "persistence_d1", "climatology", HGB1]
SEASONS = ["spring", "summer", "fall"]


def season_of(s: pd.DataFrame) -> pd.Series:
    return s["local_start"].dt.month.map(R_SEASON)


# ------------------------------------------------------------------------------------------------ table

def test_table(s: pd.DataFrame) -> pd.DataFrame:
    rows = []
    season = season_of(s)
    for m in TABLE_MODELS:
        for b in BASES:
            r = metrics_v2(s, m, b)
            row = dict(model=m, name=NAMES[m], basis=b, hours=len(s), **{k: round(v, 4) for k, v in r.items()})
            for z in SEASONS:
                row[f"nmae_{z}_pct"] = round(metrics_v2(s[season == z], m, b)["nmae_pct"], 4)
            row["source"] = "round-1 saved predictions (descriptive)" if m == HGB1 else "test_predictions_v2.parquet"
            row["label"] = lab(b)
            rows.append(row)
    return pd.DataFrame(rows)


# ------------------------------------------------------------------------------------------------ bias

def bias_table(s: pd.DataFrame) -> pd.DataFrame:
    rows = []
    keys = {"hour": s["local_start"].dt.hour, "month": s["local_start"].dt.strftime("%Y-%m")}
    for key, k in keys.items():
        for val, g in s.groupby(k):
            for m in BIAS_MODELS:
                for b in BASES:
                    r = metrics_v2(g, m, b)
                    rows.append(dict(slice=key, group=val, model=m, basis=b, hours=len(g),
                                     mean_error_mw=round(r["bias_mw"], 1), nmae_pct=round(r["nmae_pct"], 4),
                                     share_too_high_pct=round(r["share_too_high_pct"], 2), label=lab(b)))
    return pd.DataFrame(rows)


# ------------------------------------------------------------------------------------------------ backup

def overshoot_share(s: pd.DataFrame, m: str, b: str) -> tuple[pd.Series, pd.Series]:
    over = (s[m] - s[BASES[b]]).clip(lower=0)
    return over, over / s["capacity_mw"]


def reserve(s: pd.DataFrame, fleet: float) -> tuple[pd.DataFrame, pd.DataFrame]:
    season = season_of(s)
    rows, curve = [], []
    for b in BASES:
        for m in RESERVE_MODELS:
            over, share = overshoot_share(s, m, b)
            for grp, mask in [("all", pd.Series(True, index=s.index))] + [(z, season == z) for z in SEASONS]:
                for qn, q in QUANTILES.items():
                    sh = share[mask].quantile(q)
                    rows.append(dict(model=m, basis=b, season=grp, quantile=qn, hours=int(mask.sum()),
                                     overshoot_mw_test=round(over[mask].quantile(q), 0),
                                     share_of_capacity_pct=round(sh * 100, 2), mw_today_fleet=round(sh * fleet, -1),
                                     sentence=(f"{NAMES[m]}, {b} basis: about {round(sh * fleet, -1):,.0f} MW of backup to "
                                               f"cover {int(round(q * 100))} of 100 daylight hours"
                                               + ("" if grp == "all" else f" in {grp}")
                                               + f" (EIA 860M nameplate {FLEET_MONTH}, all CISO, {fleet:,.1f} MW)"),
                                     label=lab(b)))
            for c in range(50, 100):
                q = c / 100
                curve.append(dict(model=m, basis=b, coverage_pct=c, overshoot_mw_test=round(over.quantile(q), 0),
                                  share_of_capacity_pct=round(share.quantile(q) * 100, 2),
                                  mw_today_fleet=round(share.quantile(q) * fleet, -1), label=lab(b)))
    t = pd.DataFrame(rows)
    for b in BASES:
        gap = metrics_v2(s, "persistence_d2", b)["nmae_pct"] - metrics_v2(s, FINAL, b)["nmae_pct"]
        t = pd.concat([t, pd.DataFrame([dict(
            model="value_sizing", basis=b, season="all", quantile="", hours=len(s), share_of_capacity_pct=round(gap, 2),
            sentence=(f"nMAE gap, same as 2 days ago minus the final model v2, {b} basis: {gap:.2f} points, about "
                      f"{gap * TWH_PER_POINT:.1f} TWh and ${gap * MUSD_PER_POINT:,.0f} million a year at ${USD_PER_MWH} "
                      f"per MWh (D33): a size, not a savings promise. Same as 2 days ago is the delivered-output guess "
                      f"on both bases."),
            label=lab(b))])], ignore_index=True)
    return t, pd.DataFrame(curve)


def check_reserve_v1(t: pd.DataFrame) -> str:
    v1 = pd.read_csv(RESERVE_V1)
    v1 = v1[v1["model"].isin(["persistence_d2", "caiso_published"])]
    n = 0
    for r in v1.itertuples():
        mine = t[(t["model"] == r.model) & (t["basis"] == "delivered") & (t["season"] == r.season)
                 & (t["quantile"] == r.quantile)].iloc[0]
        for col in ["overshoot_mw_test", "share_of_capacity_pct", "mw_today_fleet"]:
            if float(mine[col]) != float(getattr(r, col)):
                raise SystemExit(f"STOP: {r.model} {r.season} {r.quantile} {col}: {mine[col]} against {getattr(r, col)} "
                                 f"in reserve_test.csv")
        n += 1
    return f"delivered-basis backup for CAISO and persistence D-2 equals reserve_test.csv ({n} rows x 3 columns)"


# ------------------------------------------------------------------------------------------------ bootstrap

def per_day(s: pd.DataFrame, days: pd.Index, b: str, mask=None):
    g = s if mask is None else s[mask]
    date = g["local_start"].dt.date
    sums = {m: ((g[m] - g[BASES[b]]).abs() / g["capacity_mw"]).groupby(date).sum().reindex(days, fill_value=0.0).to_numpy()
            for m in BOOT_MODELS}
    counts = date.groupby(date).size().reindex(days, fill_value=0).to_numpy()
    return sums, counts


def bootstrap(s: pd.DataFrame) -> pd.DataFrame:
    days = pd.Index(sorted(s["local_start"].dt.date.unique()))
    rows = []
    season = season_of(s)
    curt = s["curt_mwh"] > CURT_SHARE * s["capacity_mw"]
    subsets = [("all", None)] + [(z, season == z) for z in SEASONS] + [("not curtailed", ~curt), ("curtailed", curt)]
    for block in (1, 7):
        w = draw_weights(len(days)) if block == 1 else block_weights(days)
        for b in BASES:
            base = dict(basis=b, block_days=block, draws=N_DRAWS, seed=SEED, days=len(days), label=lab(b))
            boot_all = None
            for name, mask in subsets:
                sums, counts = per_day(s, days, b, mask)
                h = w @ counts
                ok = h > 0                     # a 7-day-block draw can miss a whole season; such draws are dropped
                if mask is None and not ok.all():
                    raise SystemExit("a draw has no hours at all")
                boot = {m: (w[ok] @ sums[m]) / h[ok] * 100 for m in BOOT_MODELS}
                base["draws_used"] = int(ok.sum())
                g = s if mask is None else s[mask]
                obs = {m: metrics_v2(g, m, b)["nmae_pct"] for m in BOOT_MODELS}
                if mask is None:
                    boot_all, obs_all = boot, obs
                    for m in BOOT_MODELS:
                        if abs(obs[m] - sums[m].sum() / counts.sum() * 100) > 1e-9:
                            raise SystemExit(f"per-day sums do not reproduce nMAE for {m}")
                        lo, hi = interval(boot[m])
                        rows.append(dict(**base, subset=name, kind="model_nmae", comparison=NAMES[m], hours=len(g),
                                         observed=obs[m], ci_low=lo, ci_high=hi, share_final_lower=None))
                versus = ["caiso_published", "persistence_d2", "ridge_pot", HGB1] if mask is None else ["caiso_published"]
                for m in versus:
                    d = boot[m] - boot[FINAL]
                    lo, hi = interval(d)
                    rows.append(dict(**base, subset=name, kind="difference", comparison=f"{NAMES[m]} minus final model v2",
                                     hours=len(g), observed=obs[m] - obs[FINAL], ci_low=lo, ci_high=hi,
                                     share_final_lower=float((d > 0).mean())))
            d = TARGET_FACTOR * boot_all["caiso_published"] - boot_all[FINAL]
            lo, hi = interval(d)
            kind = "h2_primary_margin" if b == "potential" else "h2_secondary_margin"
            rows.append(dict(**base, subset="all", kind=kind,
                             comparison=f"1.25 x CAISO minus final model v2, {b} basis (positive: met)", hours=len(s),
                             observed=TARGET_FACTOR * obs_all["caiso_published"] - obs_all[FINAL], ci_low=lo, ci_high=hi,
                             share_final_lower=float((d > 0).mean())))
    out = pd.DataFrame(rows)
    num = out.select_dtypes("float").columns
    out[num] = out[num].round(4)
    return out


# ------------------------------------------------------------------------------------------------ main

def main() -> None:
    print(f"Brief 11 Part 2 ({LABEL}): saved test predictions only, nothing refitted\n")
    s = load_test_v2()
    for line in check_against_saved(s):
        print("check: " + line)

    t = test_table(s)
    t.to_csv(OUT_TABLE, index=False)
    for b in BASES:
        x = t[t["basis"] == b].set_index("model")
        print(f"\nTest table, {lab(b)}, {len(s):,} hours on {s['local_start'].dt.date.nunique()} days:")
        cols = ["nmae_pct", "bias_mw", "skill_vs_persistence_d2", "p95_overshoot_mw", "p95_vs_persistence_d2_pct",
                "p95_undershoot_mw", "share_too_high_pct", "nmae_spring_pct", "nmae_summer_pct", "nmae_fall_pct"]
        with pd.option_context("display.width", 250):
            print(x[cols].round(3).to_string())

    bias = bias_table(s)
    bias.to_csv(OUT_BIAS, index=False)
    for key in ("hour", "month"):
        x = bias[(bias["slice"] == key) & bias["model"].isin([FINAL, "caiso_published"])]
        p = x.pivot_table(index="group", columns=["basis", "model"], values="mean_error_mw").round(0)
        p[("too high %", "final, potential")] = x[(x["model"] == FINAL) & (x["basis"] == "potential")].set_index("group")["share_too_high_pct"]
        p[("too high %", "final, delivered")] = x[(x["model"] == FINAL) & (x["basis"] == "delivered")].set_index("group")["share_too_high_pct"]
        print(f"\nMean error (MW, forecast minus actual) by {key}, {LABEL}:")
        with pd.option_context("display.width", 250):
            print(p.to_string())

    fleet = fleet_mw()
    res, curve = reserve(s, fleet)
    print("\ncheck: " + check_reserve_v1(res))
    res.to_csv(OUT_RESERVE, index=False)
    curve.to_csv(OUT_CURVE, index=False)
    print(f"\nBackup for today's fleet (MW; EIA 860M nameplate {FLEET_MONTH}, all CISO, {fleet:,.1f} MW), {LABEL}:")
    r = res[res["model"] != "value_sizing"]
    p = r.pivot_table(index=["basis", "season"], columns=["model", "quantile"], values="mw_today_fleet")
    with pd.option_context("display.width", 250):
        print(p[[(m, q) for m in RESERVE_MODELS for q in QUANTILES]].to_string())
    for x in res[res["model"] == "value_sizing"]["sentence"]:
        print("  " + x)

    boot = bootstrap(s)
    boot.to_csv(OUT_BOOT, index=False)
    print(f"\nBootstrap ({N_DRAWS:,} draws, seed {SEED}), {LABEL}: observed, 95% interval, share of draws final lower")
    for r in boot.itertuples():
        if r.kind == "model_nmae" and r.block_days == 7:
            continue
        sh = "" if pd.isna(r.share_final_lower) else f"  {r.share_final_lower:.1%}"
        print(f"  {r.basis:<9} {r.block_days}d {r.subset:<13} {r.kind:<19} {r.comparison:<62} {r.observed:+7.2f} "
              f"[{r.ci_low:+.2f}, {r.ci_high:+.2f}]{sh}")
    print(f"\nwritten: {', '.join(p.relative_to(REPORTS.parent).as_posix() for p in (OUT_TABLE, OUT_BIAS, OUT_RESERVE, OUT_CURVE, OUT_BOOT))}")


if __name__ == "__main__":
    main()
