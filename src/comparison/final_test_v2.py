"""The one test run of the final model v2 (Brief 11). Frozen spec: reports/final_model_spec_v2.md.

    python -m src.comparison.final_test_v2                  dry run: tunes and refits on the 763 training and
                                                            validation days, checks the frozen settings; reads
                                                            no test row
    python -m src.comparison.final_test_v2 --final-test-v2  the test run, once (refuses to run a second time)

Round 2, final model v2. The round-1 model, spec, hypotheses and results (final_test.py,
final_model_spec.md, hypotheses.md, final_results_test.csv) are not touched.

Final model: rf_pot_nocap (Brief 10, Decision D35), RandomForestRegressor with 300 trees, trained on the
potential target cf_pot = (eia_mw + curt_mwh) / capacity_mw, 19 features (MAIN_FEATURES without
capacity_mw), clipped to 0 to 1 and multiplied by capacity_mw. Comparison forecasts on test: ridge_pot
(same target and features, median fill), climatology (mean cf_pot by month and Pacific hour),
persistence_d2, persistence_d1, caiso_published (equal to caiso_adjusted on the potential basis).

Settings come from the inner split of final_model_spec.md: the last 10% of the 763 days (76 days,
2026-01-24 to 2026-04-09) after a 1-day gap; inner fit 2024-03-08 to 2026-01-22. They must equal FROZEN
below and the frozen-settings line of the spec, or the run stops before any test row is read.

Guards on --final-test-v2 (checked in this order, before any test row is read):
  1. reports/final_results_test_v2.csv or data/processed/test_predictions_v2.parquet exists
  2. uncommitted or untracked changes in the spec, hypotheses_v2, src/comparison, src/modeling, src/processing
  3. the frozen-settings line of the spec differs from FROZEN
  4. settings chosen on the inner split (training and validation days only) differ from FROZEN

Scoring: test period (Pacific dates 2026-04-10 to 2026-10-17), D27 common hours (2,457), on two bases:
potential (actual = eia_mw + curt_mwh, primary) and delivered (actual = eia_mw). Writes
reports/final_results_test_v2.csv (long format of final_results_test.csv plus a basis column) and
data/processed/test_predictions_v2.parquet (not committed).
"""

from __future__ import annotations

import argparse
import ast
import subprocess

import numpy as np
import pandas as pd

from src.comparison.candidates import make, tune
from src.comparison.common import BASES, CLOUD_BINS, CLOUD_LABELS, CURT_SHARE, SEASON
from src.modeling.features import MAIN_FEATURES, assert_no_leak, assert_tv_only, build_features, load_tv_table
from src.modeling.final_test import final_masks
from src.modeling.models import SEED, fit_climatology, ridge_model, tune_ridge
from src.processing.build_hourly_table import OUT_TABLE, PROCESSED, ROOT, TEST_START
from src.processing.score_references import score_frame

OUT_CSV = ROOT / "reports" / "final_results_test_v2.csv"
OUT_PRED = PROCESSED / "test_predictions_v2.parquet"
SPEC = ROOT / "reports" / "final_model_spec_v2.md"
HYP = ROOT / "reports" / "hypotheses_v2.md"
GUARD_PATHS = ["reports/final_model_spec_v2.md", "reports/hypotheses_v2.md", "src/comparison", "src/modeling",
               "src/processing"]
FEATURES = [f for f in MAIN_FEATURES if f != "capacity_mw"]
FINAL = "rf_pot_nocap"
MODELS = [FINAL, "ridge_pot", "climatology", "persistence_d2", "persistence_d1", "caiso_published"]
N_TEST = 2457
TARGET_FACTOR = 1.25
LABEL = "round 2, final model v2"
SPEC_PREFIX = "frozen-settings:"

# Settings chosen on the inner split by the dry run on 2026-12-05 (reports/final_model_spec_v2.md).
FROZEN: dict | None = {FINAL: {"max_depth": 12, "min_samples_leaf": 5, "max_features": 1.0},
                       "ridge_pot": {"alpha": 100.0}}


def add_potential(feat: pd.DataFrame, df: pd.DataFrame) -> pd.DataFrame:
    feat["curt_mwh"] = df["curt_mwh"]
    feat["cf_pot"] = (df["eia_mw"] + df["curt_mwh"]) / df["capacity_mw"]
    return feat


def fit_final_v2(feat_tv: pd.DataFrame):
    """Tune on the final inner split and refit on all training and validation fit rows with cf_pot present."""
    assert_tv_only(feat_tv, "fit_final_v2")
    assert_no_leak(feat_tv[FEATURES])
    m = final_masks(feat_tv["local_start"])
    fit = feat_tv["fit_row"] & feat_tv["cf_pot"].notna()
    tr, i_fit, i_val = m["train"] & fit, m["inner_fit"] & fit, m["inner_val"] & fit
    X, y = feat_tv[FEATURES], feat_tv["cf_pot"]
    rf_params, rf_log = tune("rf", X[i_fit], y[i_fit], X[i_val], y[i_val])
    alpha, ridge_log = tune_ridge(X[i_fit], y[i_fit], X[i_val], y[i_val])
    rf = make("rf", rf_params).fit(X[tr], y[tr])
    ridge = ridge_model(alpha).fit(X[tr], y[tr])
    month = feat_tv["local_start"].dt.month
    clim = fit_climatology(feat_tv.loc[tr, ["hour"]], y[tr], month[tr])
    n_days, inner_days, inner_start, inner_fit_end = m["dates"]
    settings = {FINAL: rf_params, "ridge_pot": {"alpha": alpha}}
    info = dict(train_days=n_days, train_rows=int(tr.sum()), inner_days=inner_days, inner_val_start=str(inner_start),
                inner_fit_end=str(inner_fit_end), inner_fit_rows=int(i_fit.sum()), inner_val_rows=int(i_val.sum()),
                rf_inner=rf_log, ridge_inner=ridge_log)

    def predict(feat: pd.DataFrame) -> pd.DataFrame:
        Xp = feat[FEATURES]
        out = pd.DataFrame(index=feat.index)
        out[FINAL] = np.clip(rf.predict(Xp), 0, 1)
        out["ridge_pot"] = np.clip(ridge.predict(Xp), 0, 1)
        out["climatology"] = np.clip(clim(feat[["hour"]], feat["local_start"].dt.month), 0, 1)
        return out.mul(feat["capacity_mw"], axis=0)
    return predict, settings, info


def git(*args: str) -> str:
    return subprocess.run(["git", *args], cwd=ROOT, capture_output=True, text=True, check=True).stdout.strip()


def spec_settings(spec_text: str) -> dict:
    """Parse 'frozen-settings: rf_pot_nocap max_depth=None min_samples_leaf=5 max_features=1.0; ridge_pot alpha=100.0'."""
    lines = [ln.strip().strip("`") for ln in spec_text.splitlines() if ln.strip().strip("`").startswith(SPEC_PREFIX)]
    if len(lines) != 1:
        raise SystemExit(f"{SPEC.name}: expected exactly one '{SPEC_PREFIX}' line, found {len(lines)}")
    out = {}
    for part in lines[0][len(SPEC_PREFIX):].split(";"):
        name, *kv = part.split()
        out[name] = {k: ast.literal_eval(v) for k, v in (x.split("=", 1) for x in kv)}
    return out


def check_guards(out_csv=OUT_CSV, out_pred=OUT_PRED, spec=SPEC) -> None:
    """Guards 1 to 3. Raises SystemExit before any test row is read."""
    for p in (out_csv, out_pred):
        if p.exists():
            raise SystemExit(f"{p.name} exists: the v2 test has already run once; it is not run again")
    dirty = git("status", "--porcelain", "--untracked-files=all", "--", *GUARD_PATHS)
    if dirty:
        raise SystemExit("frozen spec, hypotheses or code has uncommitted or untracked changes; commit them before "
                         "the test run:\n" + dirty)
    if FROZEN is None:
        raise SystemExit("FROZEN is not set in final_test_v2.py")
    if spec_settings(spec.read_text(encoding="utf-8")) != FROZEN:
        raise SystemExit(f"the '{SPEC_PREFIX}' line of {spec.name} differs from FROZEN in final_test_v2.py")


def check_settings(settings: dict) -> None:
    """Guard 4: the settings chosen on the inner split must equal FROZEN."""
    same = FROZEN is not None and settings == FROZEN
    print(f"  matches FROZEN: {'yes' if same else 'NO'}")
    if not same:
        raise SystemExit("settings differ from FROZEN; stop before any test row is read")


def print_fit(settings: dict, info: dict) -> None:
    print(f"Refit on {info['train_days']} days ({info['train_rows']:,} fit rows with curt_mwh present); inner split: "
          f"last {info['inner_days']} days from {info['inner_val_start']} ({info['inner_val_rows']:,} rows), inner fit "
          f"to {info['inner_fit_end']} ({info['inner_fit_rows']:,} rows); {len(FEATURES)} features; seed {SEED}")
    print("  rf inner nMAE (%), 300 trees, potential target:")
    for k, s in sorted(info["rf_inner"].items(), key=lambda kv: kv[1]):
        print(f"    {k:<55} {s:.3f}")
    print("  ridge_pot inner nMAE (%): " + ", ".join(f"alpha {a}: {s * 100:.3f}" for a, s in info["ridge_inner"].items()))
    print(f"  chosen: {settings}")
    print(f"  {SPEC_PREFIX} {FINAL} " + " ".join(f"{k}={v!r}" for k, v in settings[FINAL].items())
          + f"; ridge_pot alpha={settings['ridge_pot']['alpha']!r}")


def metrics_v2(g: pd.DataFrame, model: str, basis: str) -> dict[str, float]:
    """As score_models.metrics, with every forecast and reference scored against the basis actual."""
    a = g[BASES[basis]]
    err = g[model] - a
    big = a > 0.05 * g["capacity_mw"]
    out = {"nmae_pct": (err.abs() / g["capacity_mw"]).mean() * 100, "mae_mw": err.abs().mean(),
           "rmse_mw": np.sqrt((err ** 2).mean()), "bias_mw": err.mean(),
           "p95_overshoot_mw": err.clip(lower=0).quantile(0.95), "p95_undershoot_mw": (-err).clip(lower=0).quantile(0.95),
           "mape_pct": (err[big].abs() / a[big]).mean() * 100, "share_too_high_pct": (err > 0).mean() * 100}
    for ref in ("persistence_d2", "caiso_published"):
        out[f"skill_vs_{ref}"] = 1 - out["rmse_mw"] / np.sqrt(((g[ref] - a) ** 2).mean())
    p2 = g["persistence_d2"] - a
    out["p95_vs_persistence_d2_pct"] = (out["p95_overshoot_mw"] / p2.clip(lower=0).quantile(0.95) - 1) * 100
    out["p95_undershoot_vs_persistence_d2_pct"] = (out["p95_undershoot_mw"] / (-p2).clip(lower=0).quantile(0.95) - 1) * 100
    return {k: float(v) for k, v in out.items()}


def long_rows_v2(scored: pd.DataFrame) -> pd.DataFrame:
    rows = []
    ls = scored["local_start"]
    slices = {"month": ls.dt.strftime("%Y-%m"), "season": ls.dt.month.map(SEASON), "hour": ls.dt.hour,
              "cloud_d2": pd.cut(scored["cloud_cover_previous_day2"], CLOUD_BINS, labels=CLOUD_LABELS).astype(str),
              "curtailed": pd.Series(np.where(scored["curt_mwh"] > CURT_SHARE * scored["capacity_mw"], "yes", "no"),
                                     index=scored.index)}
    brief = ["nmae_pct", "bias_mw", "rmse_mw", "p95_overshoot_mw"]
    for model in MODELS:
        for basis in BASES:
            lab = f"{LABEL}, {basis} basis"
            for k, v in metrics_v2(scored, model, basis).items():
                rows.append(dict(model=model, basis=basis, fold="test_pooled", metric=k, group="all", value=round(v, 4),
                                 hours=len(scored), label=lab))
            for key, s in slices.items():
                for val, g in scored.groupby(s):
                    for k, v in metrics_v2(g, model, basis).items():
                        if k in brief:
                            rows.append(dict(model=model, basis=basis, fold="test_pooled", metric=k, group=f"{key}={val}",
                                             value=round(v, 4), hours=len(g), label=lab))
    return pd.DataFrame(rows)


def hypotheses_v2(res: pd.DataFrame) -> None:
    g = lambda m, k, b="potential", grp="all": float(res[(res["model"] == m) & (res["metric"] == k) & (res["basis"] == b)
                                                         & (res["group"] == grp)]["value"].iloc[0])
    v = lambda ok: "supported" if ok else "not supported"
    print("\nPre-registered hypotheses (reports/hypotheses_v2.md), test numbers; potential basis decides, delivered reported:")
    s, sd = g(FINAL, "skill_vs_persistence_d2"), g(FINAL, "skill_vs_persistence_d2", "delivered")
    print(f"  H1 skill vs persistence D-2 >= 0.30: {s:.3f} -> {v(s >= 0.30)} (delivered: {sd:.3f})")
    f, c = g(FINAL, "nmae_pct"), g("caiso_published", "nmae_pct")
    fd, cd = g(FINAL, "nmae_pct", "delivered"), g("caiso_published", "nmae_pct", "delivered")
    p_ok, s_ok = f <= TARGET_FACTOR * c, fd <= TARGET_FACTOR * cd
    h2 = "supported" if p_ok and s_ok else "partly supported" if (p_ok or s_ok) else "not supported"
    print(f"  H2 primary {f:.4f}% vs 1.25 x CAISO {TARGET_FACTOR * c:.4f}% ({'met' if p_ok else 'missed'}); secondary, "
          f"delivered, {fd:.4f}% vs 1.25 x CAISO as published {TARGET_FACTOR * cd:.4f}% ({'met' if s_ok else 'missed'}) -> {h2}")
    r, rd = g("ridge_pot", "nmae_pct"), g("ridge_pot", "nmae_pct", "delivered")
    print(f"  H3 nMAE below ridge_pot: {f:.2f}% vs {r:.2f}% -> {v(f < r)} (delivered: {fd:.2f}% vs {rd:.2f}%)")
    lo, hi = g(FINAL, "nmae_pct", grp="cloud_d2=0-10"), g(FINAL, "nmae_pct", grp="cloud_d2=60-100")
    lod, hid = (g(FINAL, "nmae_pct", "delivered", "cloud_d2=0-10"), g(FINAL, "nmae_pct", "delivered", "cloud_d2=60-100"))
    print(f"  H4 60-100% cloud above 0-10%: {hi:.2f}% vs {lo:.2f}% ({hi - lo:+.2f} points) -> {v(hi > lo)} "
          f"(delivered: {hid:.2f}% vs {lod:.2f}%)")
    p, pd_ = g(FINAL, "p95_vs_persistence_d2_pct"), g(FINAL, "p95_vs_persistence_d2_pct", "delivered")
    print(f"  H5 P95 overshoot at least 20% below persistence D-2: {p:+.1f}% -> {v(p <= -20)} (delivered: {pd_:+.1f}%)")


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--final-test-v2", action="store_true", help="score the locked test set with the v2 model (run once)")
    args = ap.parse_args()

    if not args.final_test_v2:
        print("DRY RUN, no test row is read (add --final-test-v2 for the one v2 test run)\n")
        df_tv = load_tv_table()
        _, settings, info = fit_final_v2(add_potential(build_features(df_tv), df_tv))
        print_fit(settings, info)
        if FROZEN is not None:
            check_settings(settings)
        return

    print(f"{LABEL.upper()}: TEST RUN 1 OF 1\n")
    check_guards()
    print(f"code version: {git('rev-parse', '--short', 'HEAD')} (frozen spec: {SPEC.relative_to(ROOT).as_posix()}, "
          f"hypotheses: {HYP.relative_to(ROOT).as_posix()})")

    df_tv = load_tv_table()                                       # training and validation days only
    predict, settings, info = fit_final_v2(add_potential(build_features(df_tv), df_tv))
    print_fit(settings, info)
    check_settings(settings)

    df = pd.read_parquet(OUT_TABLE)                               # first read of test rows
    feat = add_potential(build_features(df, allow_test=True), df)
    test = df["local_start"] >= TEST_START
    refs = score_frame(df[test], "d14", "clipped")
    pred = predict(feat[test & df["daylight"]])
    out = refs.loc[pred.index, ["local_start", "actual", "actual_adjusted", "capacity_mw", "common",
                                "persistence_d2", "persistence_d1", "caiso_published", "caiso_adjusted"]].join(pred)
    out["curt_mwh"] = df.loc[out.index, "curt_mwh"]
    out["cloud_cover_previous_day2"] = df.loc[out.index, "cloud_cover_previous_day2"]
    out["fold"] = "test"
    scored = out[out["common"]]
    if len(scored) != N_TEST:
        raise ValueError(f"{len(scored)} common test hours, expected {N_TEST}")
    if scored[MODELS].isna().any().any():
        raise ValueError("a forecast is blank on a common test hour")
    PROCESSED.mkdir(parents=True, exist_ok=True)
    out.to_parquet(OUT_PRED)

    res = long_rows_v2(scored)
    res.to_csv(OUT_CSV, index=False)

    print(f"\nTest hours scored (D27 common): {len(scored):,} on {scored['local_start'].dt.date.nunique()} days, "
          f"{scored['local_start'].min():%Y-%m-%d} to {scored['local_start'].max():%Y-%m-%d}")
    cols = {"nmae_pct": "nMAE %", "bias_mw": "bias_MW", "skill_vs_persistence_d2": "skill_P2",
            "p95_overshoot_mw": "P95_over_MW", "p95_vs_persistence_d2_pct": "over_vs_P2_%",
            "p95_undershoot_mw": "P95_under_MW", "share_too_high_pct": "too_high_%"}
    for basis in BASES:
        t = res[(res["group"] == "all") & (res["basis"] == basis)].pivot(index="model", columns="metric", values="value")
        print(f"\n{LABEL}, {basis} basis, pooled:")
        with pd.option_context("display.width", 220):
            print(t.loc[MODELS, list(cols)].rename(columns=cols).round(3).to_string())
    for prefix in ("season=", "cloud_d2=", "curtailed="):
        x = res[res["group"].str.startswith(prefix) & (res["metric"] == "nmae_pct")]
        t = x.pivot_table(index="group", columns=["basis", "model"], values="value")
        t = t.loc[:, [(b, m) for b in BASES for m in (FINAL, "caiso_published", "persistence_d2")]].round(2)
        print(f"\nnMAE (%) by {prefix[:-1]}, {LABEL}:")
        with pd.option_context("display.width", 220):
            print(t.to_string())
    hypotheses_v2(res)
    print(f"\nwritten: {OUT_CSV.relative_to(ROOT).as_posix()} ({len(res):,} rows); "
          f"{OUT_PRED.relative_to(ROOT).as_posix()} (not committed)")


if __name__ == "__main__":
    main()
