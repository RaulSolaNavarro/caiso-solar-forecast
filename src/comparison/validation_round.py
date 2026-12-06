"""Task B (Brief 10): the validation round, potential basis primary. Validation only, test locked.

Run from the repo root, after build_hourly_table (and src.comparison.target_check, Task A):
    python -m src.comparison.validation_round
    python -m src.comparison.validation_round --cache-dir <folder>   reuse per-candidate predictions saved there

Plan and rule pre-registered in reports/model_comparison_plan.md (commit 2b9f718).

1. Reproduction first: hgb_del and ridge_del are fitted and scored on the delivered basis; HGB 4.02% (folds
   4.60, 3.12, 3.91, 4.47), ridge 4.70%, CAISO as published 4.51%, CAISO against EIA + curt_mwh 2.75%.
   Stops if any differs by more than 0.01 points.
2. Every family in candidates.FAMILIES on both targets (<family>_del, <family>_pot), D29 folds, inner split.
3. The best trained candidate by pooled potential-basis nMAE is refitted without capacity_mw (<best>_nocap).
4. Scores on the D27 common hours (4,508), per fold and pooled, potential and delivered basis.
5. Switch rule (Raúl, pre-registered): a challenger replaces the incumbent (hgb_del) only if its potential-basis
   nMAE is lower in at least 3 of 4 folds AND lower pooled by at least 0.15 points. Among qualifying candidates
   take the lowest pooled, unless a simpler qualifying candidate (simplicity order ols, ridge, tree, knn, rf,
   hgb) is within 0.05 points of it; then the simpler one (the simplest such family, then its lowest pooled).

Writes data/processed/model_comparison_oof.parquet (not committed), reports/model_comparison_validation.csv
(long format, with a basis column) and reports/model_comparison_decision.md.
"""

from __future__ import annotations

import argparse
import json
import time
from pathlib import Path

import pandas as pd

from src.comparison.candidates import FAMILIES, FILLED, run_fold
from src.comparison.common import (BASES, CLOUD_LABELS, LABEL_VAL, N_VAL, OUT_OOF, REPORTS, basis_metrics,
                                   groupings, load_all)
from src.modeling.features import MAIN_FEATURES, assert_tv_only
from src.modeling.folds import fold_masks
from src.modeling.models import fit_climatology
from src.modeling.score_models import OUT_OOF as SAVED_OOF

OUT_CSV = REPORTS / "model_comparison_validation.csv"
OUT_MD = REPORTS / "model_comparison_decision.md"
INCUMBENT = "hgb_del"
REFS = ["persistence_d2", "caiso_published", "caiso_adjusted", "climatology"]
TARGET_COL = {"del": "cf", "pot": "cf_pot"}
RULE_FOLDS, RULE_POOLED, RULE_TIE = 3, 0.15, 0.05
TOL = 0.01
EPS = 1e-9            # floating-point allowance when comparing margins with 0.15 and 0.05
REPRO = [("hgb_del", "delivered", "pooled", 4.02), ("hgb_del", "delivered", 1, 4.60),
         ("hgb_del", "delivered", 2, 3.12), ("hgb_del", "delivered", 3, 3.91), ("hgb_del", "delivered", 4, 4.47),
         ("ridge_del", "delivered", "pooled", 4.70), ("caiso_published", "delivered", "pooled", 4.51),
         ("caiso_adjusted", "potential", "pooled", 2.75)]


def family_of(name: str) -> str:
    return name.split("_")[0]


def base_frame(df, feat, refs, folds) -> pd.DataFrame:
    """Validation daylight rows of the 4 folds with references, actuals and grouping columns."""
    parts = []
    for fr in folds.itertuples():
        m = fold_masks(feat["local_start"], fr)
        val = m["val"] & feat["daylight"]
        p = pd.DataFrame(index=feat.index[val])
        p["fold"] = fr.fold
        tr = m["train"] & feat["fit_row"]
        month = feat["local_start"].dt.month
        clim = fit_climatology(feat.loc[tr, ["hour"]], feat.loc[tr, "cf"], month[tr])
        p["climatology"] = clim(feat.loc[val, ["hour"]], month[val]) * feat.loc[val, "capacity_mw"]
        parts.append(p)
    oof = pd.concat(parts)
    for c in ["persistence_d2", "caiso_published", "caiso_adjusted", "actual", "actual_adjusted", "capacity_mw",
              "common", "local_start"]:
        oof[c] = refs.loc[oof.index, c]
    oof["curt_mwh"] = df.loc[oof.index, "curt_mwh"]
    oof["cloud_cover_previous_day2"] = df.loc[oof.index, "cloud_cover_previous_day2"]
    assert_tv_only(oof, "base frame")
    return oof


def fit_candidate(feat, folds, name, family, target, features, log, cache: Path | None) -> pd.Series:
    if cache is not None and (cache / f"{name}.parquet").exists():
        s = pd.read_parquet(cache / f"{name}.parquet")["mw"]
        log.extend(json.loads((cache / f"{name}.json").read_text()))
        print(f"  {name:<16} loaded from cache")
        return s
    parts, mine = [], []
    for fr in folds.itertuples():
        t0 = time.time()
        cf, info = run_fold(feat, fr, family, TARGET_COL[target], features)
        parts.append(cf * feat.loc[cf.index, "capacity_mw"])
        rec = {"fold": fr.fold, "model": name, "seconds": round(time.time() - t0, 1), **info}
        mine.append(rec)
        shown = {k: v for k, v in info.items() if k not in ("inner_nmae_pct",)}
        print(f"  fold {fr.fold} {name:<16} {', '.join(f'{k}={v}' for k, v in shown.items())} ({rec['seconds']} s)")
    s = pd.concat(parts)
    log.extend(mine)
    if cache is not None:
        cache.mkdir(parents=True, exist_ok=True)
        s.rename("mw").to_frame().to_parquet(cache / f"{name}.parquet")
        (cache / f"{name}.json").write_text(json.dumps(mine, default=str))
    return s


def score_table(scored: pd.DataFrame, models: list[str]) -> pd.DataFrame:
    rows = []
    for model in models:
        for basis in BASES:
            for fold, g in [("pooled", scored)] + [(str(k), x) for k, x in scored.groupby("fold")]:
                for k, v in basis_metrics(g, model, basis).items():
                    rows.append(dict(model=model, basis=basis, fold=fold, metric=k, group="all", value=round(v, 4),
                                     hours=len(g), label=f"validation round, {basis} basis"))
    return pd.DataFrame(rows)


def breakdown_rows(scored: pd.DataFrame, models: list[str]) -> pd.DataFrame:
    rows = []
    for model in models:
        for key, s in groupings(scored).items():
            for val, g in scored.groupby(s):
                for k, v in basis_metrics(g, model, "potential").items():
                    if k in ("nmae_pct", "bias_mw", "rmse_mw"):
                        rows.append(dict(model=model, basis="potential", fold="pooled", metric=k, group=f"{key}={val}",
                                         value=round(v, 4), hours=len(g), label=LABEL_VAL))
    return pd.DataFrame(rows)


def switch_rule(pool: dict, per: dict, challengers: list[str]) -> tuple[pd.DataFrame, str, str]:
    inc = pool[INCUMBENT]
    rows = []
    for c in challengers:
        wins = sum(per[c][k] < per[INCUMBENT][k] for k in (1, 2, 3, 4))
        margin = inc - pool[c]
        rows.append(dict(model=c, family=family_of(c), pooled_pot=pool[c], margin_vs_incumbent=margin,
                         folds_lower=wins, folds_ok=wins >= RULE_FOLDS, pooled_ok=margin >= RULE_POOLED - EPS,
                         qualifies=wins >= RULE_FOLDS and margin >= RULE_POOLED - EPS))
    t = pd.DataFrame(rows).sort_values("pooled_pot")
    q = t[t["qualifies"]]
    if q.empty:
        return t, INCUMBENT, "No challenger qualifies, so the incumbent stays."
    best = q.iloc[0]
    rank = {f: i for i, f in enumerate(FAMILIES)}
    simpler = q[(q["family"].map(rank) < rank[best["family"]]) & (q["pooled_pot"] - best["pooled_pot"] <= RULE_TIE + EPS)]
    if simpler.empty:
        return t, best["model"], (f"{best['model']} has the lowest pooled error among qualifying candidates and no simpler "
                                  f"qualifying candidate is within {RULE_TIE} points of it.")
    pick = simpler.assign(r=simpler["family"].map(rank)).sort_values(["r", "pooled_pot"]).iloc[0]
    return t, pick["model"], (f"{best['model']} has the lowest pooled error among qualifying candidates, but the simpler "
                              f"{pick['model']} is within {RULE_TIE} points of it ({pick['pooled_pot'] - best['pooled_pot']:.3f}), "
                              "so the simpler one wins.")


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--cache-dir", type=Path, default=None)
    args = ap.parse_args()
    t_all = time.time()
    print("TASK B, VALIDATION ONLY, TEST LOCKED (no row with a Pacific date from 2026-04-10 is read past load)\n")
    df, feat, refs, folds = load_all()
    oof = base_frame(df, feat, refs, folds)
    log: list[dict] = []
    timing: dict[str, float] = {}

    def fit(name, family, target, features=MAIN_FEATURES):
        t0 = time.time()
        oof[name] = fit_candidate(feat, folds, name, family, target, features, log, args.cache_dir)
        timing[name] = time.time() - t0

    # 1. Reproduction first
    print("Step 1, reproduction (delivered basis unless stated), settings chosen on the inner split:")
    fit("hgb_del", "hgb", "del")
    fit("ridge_del", "ridge", "del")
    scored = oof[oof["common"]]
    if len(scored) != N_VAL:
        raise SystemExit(f"common hours {len(scored)}, expected {N_VAL}")
    fails = []
    print(f"\n  {'check':<44} {'recomputed':>10} {'expected':>9}")
    for model, basis, fold, want in REPRO:
        g = scored if fold == "pooled" else scored[scored["fold"] == fold]
        got = basis_metrics(g, model, basis)["nmae_pct"]
        ok = abs(got - want) <= TOL
        fails += [] if ok else [model]
        name = f"{model} {basis} {'pooled' if fold == 'pooled' else f'fold {fold}'}"
        print(f"  {name:<44} {got:>9.4f}% {want:>8.2f}%  {'ok' if ok else 'DIFFERS'}")
    saved = pd.read_parquet(SAVED_OOF)
    for mine, theirs in [("hgb_del", "hgb"), ("ridge_del", "ridge")]:
        d = (oof[mine] - saved.loc[oof.index, theirs]).abs().max()
        print(f"  {mine} against saved oof_predictions.parquet '{theirs}', largest hourly difference: {d:.6f} MW")
    if fails:
        raise SystemExit("STOP: a reproduction check differs by more than 0.01 points")
    print("  All reproduction checks passed.\n")

    # 2. Every family on both targets
    print("Step 2, every family on both targets (choices per fold on the inner split):")
    for family in FAMILIES:
        for target in ("del", "pot"):
            name = f"{family}_{target}"
            if name not in oof:
                fit(name, family, target)
    trained = [f"{f}_{t}" for f in FAMILIES for t in ("del", "pot")]
    scored = oof[oof["common"]]
    pool = {m: basis_metrics(scored, m, "potential")["nmae_pct"] for m in trained}
    best = min(pool, key=pool.get)

    # 3. Best without capacity_mw
    nocap = f"{best}_nocap"
    print(f"\nStep 3, best trained candidate by pooled potential-basis nMAE: {best} ({pool[best]:.3f}%); refit as {nocap}:")
    fit(nocap, family_of(best), best.split("_")[1], [f for f in MAIN_FEATURES if f != "capacity_mw"])

    candidates = trained + [nocap]
    scored = oof[oof["common"]]
    if scored[REFS + candidates].isna().any().any():
        raise ValueError("a forecast is blank on a common hour")
    oof.to_parquet(OUT_OOF)

    # 4. Scores
    models = REFS + candidates
    res = score_table(scored, models)
    for basis in BASES:
        a = res[(res["model"] == "caiso_published") & (res["basis"] == basis)]["value"].values
        b = res[(res["model"] == "caiso_adjusted") & (res["basis"] == basis)]["value"].values
        if not (a == b).all():
            raise ValueError(f"caiso_published and caiso_adjusted differ on the {basis} basis")
    v = lambda m, b, f, k="nmae_pct": res[(res["model"] == m) & (res["basis"] == b) & (res["fold"] == str(f))
                                         & (res["metric"] == k)]["value"].iloc[0]
    pool = {m: basis_metrics(scored, m, "potential")["nmae_pct"] for m in models}
    per = {m: {k: basis_metrics(scored[scored["fold"] == k], m, "potential")["nmae_pct"] for k in (1, 2, 3, 4)}
           for m in models}

    # 5. Switch rule
    rule, winner, why = switch_rule(pool, per, [c for c in candidates if c != INCUMBENT])
    shown = [INCUMBENT] + ([winner] if winner != INCUMBENT else [rule.iloc[0]["model"]])
    br = breakdown_rows(scored, shown)
    out = pd.concat([res, br], ignore_index=True)
    out.to_csv(OUT_CSV, index=False)

    lb = []
    for m in sorted(models, key=lambda m: pool[m]):
        wins = sum(per[m][k] < per[INCUMBENT][k] for k in (1, 2, 3, 4)) if m != INCUMBENT else None
        lb.append({"model": m, "pot_nMAE": round(pool[m], 2),
                   **{f"pot_f{k}": round(per[m][k], 2) for k in (1, 2, 3, 4)},
                   "pot_bias_MW": round(v(m, "potential", "pooled", "bias_mw")),
                   "pot_skill": round(v(m, "potential", "pooled", "skill_vs_persistence_d2"), 3),
                   "pot_P95_MW": round(v(m, "potential", "pooled", "p95_overshoot_mw")),
                   "del_nMAE": round(v(m, "delivered", "pooled"), 2),
                   "del_bias_MW": round(v(m, "delivered", "pooled", "bias_mw")),
                   "del_skill": round(v(m, "delivered", "pooled", "skill_vs_persistence_d2"), 3),
                   "del_P95_MW": round(v(m, "delivered", "pooled", "p95_overshoot_mw")),
                   "folds_beat_inc": "" if wins is None else wins,
                   "note": "incumbent" if m == INCUMBENT else "reference" if m in REFS else ""})
    lb = pd.DataFrame(lb)
    print(f"\nLeaderboard, {LABEL_VAL} (sorted), with the delivered basis alongside. {len(scored):,} D27 common hours, "
          f"4 folds. Skill = 1 - RMSE / RMSE of persistence D-2 on the same basis.")
    with pd.option_context("display.width", 260, "display.max_columns", 30):
        print(lb.to_string(index=False))
    print("\ncaiso_published and caiso_adjusted are the same forecast: their numbers are identical on both bases (checked).")
    print(f"Median fill (training rows) used by: {', '.join(f for f in FAMILIES if f in FILLED)}; "
          f"trees, forests and HGB take blanks as they are.")

    print(f"\nSwitch rule (pre-registered): lower than {INCUMBENT} in at least {RULE_FOLDS} of 4 folds AND lower pooled by "
          f"at least {RULE_POOLED} points, potential basis. Incumbent pooled: {pool[INCUMBENT]:.3f}%.")
    with pd.option_context("display.width", 200):
        print(rule.assign(pooled_pot=rule["pooled_pot"].round(3),
                          margin_vs_incumbent=rule["margin_vs_incumbent"].round(3)).to_string(index=False))
    print(f"\nVerdict: winner = {winner}. {why}")

    print(f"\nWhere the difference comes from, {LABEL_VAL}, nMAE % (hours):")
    piv = br[br["metric"] == "nmae_pct"].pivot_table(index="group", columns="model", values="value")
    piv["hours"] = br[(br["metric"] == "nmae_pct") & (br["model"] == INCUMBENT)].set_index("group")["hours"]
    order = [g for k in ("season", "month", "cloud_d2", "curtailed") for g in piv.index if g.startswith(k + "=")]
    seas = {"season=" + s: i for i, s in enumerate(["spring", "summer", "fall", "winter"])}
    cl = {f"cloud_d2={c}": i for i, c in enumerate(CLOUD_LABELS)}
    order.sort(key=lambda g: (["season", "month", "cloud_d2", "curtailed"].index(g.split("=")[0]),
                              seas.get(g, cl.get(g, 0)), g))
    piv = piv.loc[order]
    piv["diff"] = piv[shown[1]] - piv[INCUMBENT]
    print(piv.round(2).to_string())

    write_decision(lb, rule, winner, why, pool, per, piv, shown, len(scored), timing)
    print(f"\nRuntime: " + ", ".join(f"{k} {s:.0f} s" for k, s in timing.items()) + f"; total {time.time() - t_all:.0f} s")
    pd.DataFrame(log).drop(columns="inner_nmae_pct").to_csv(Path(args.cache_dir or OUT_OOF.parent) / "model_comparison_choices.csv",
                                                             index=False)
    print(f"written: {OUT_CSV.relative_to(REPORTS.parent).as_posix()} ({len(out):,} rows), "
          f"{OUT_MD.relative_to(REPORTS.parent).as_posix()}, {OUT_OOF.relative_to(REPORTS.parent).as_posix()} (not committed)")


def write_decision(lb, rule, winner, why, pool, per, piv, shown, hours, timing) -> None:
    inc = pool[INCUMBENT]
    f = lambda x: f"{x:.2f}%"
    lines = [
        "# Model comparison round: decision (validation only)", "",
        f"Validation round, potential basis. Written by `python -m src.comparison.validation_round`. Plan and rule "
        f"pre-registered in `reports/model_comparison_plan.md` (commit `2b9f718`) before any model code existed. "
        f"No test row was read to train, tune or select anything, and `final_test.py` was not run.", "",
        "## The rule (written before the run)", "",
        "- Basis: potential output, actual = `eia_mw + curt_mwh` (`actual_adjusted`, D27), on the D27 common hours "
        f"of the 4 D29 validation folds ({hours:,} hours).",
        f"- A challenger replaces the incumbent (`{INCUMBENT}`: HGB trained on delivered output, refitted per fold "
        f"with settings from the inner split) only if it is lower in at least {RULE_FOLDS} of 4 folds AND lower pooled "
        f"by at least {RULE_POOLED} points.",
        f"- Ties go to the simpler model (ols, ridge, tree, knn, rf, hgb): among qualifying candidates take the lowest "
        f"pooled error, unless a simpler qualifying candidate is within {RULE_TIE} points of it.", "",
        "## The numbers", "",
        f"Incumbent `{INCUMBENT}`: {f(inc)} pooled, folds "
        + ", ".join(f"{per[INCUMBENT][k]:.2f}" for k in (1, 2, 3, 4)) + " (potential basis).", "",
        "| Model | Potential nMAE | Fold 1 | Fold 2 | Fold 3 | Fold 4 | Folds below incumbent | Delivered nMAE | Note |",
        "|---|---|---|---|---|---|---|---|---|"]
    for r in lb.itertuples():
        lines.append(f"| {r.model} | {f(r.pot_nMAE)} | {r.pot_f1:.2f} | {r.pot_f2:.2f} | {r.pot_f3:.2f} | {r.pot_f4:.2f} "
                     f"| {r.folds_beat_inc} | {f(r.del_nMAE)} | {r.note} |")
    lines += ["", "Switch rule, every challenger:", "",
              "| Challenger | Pooled | Points below incumbent | Folds lower | Qualifies |", "|---|---|---|---|---|"]
    for r in rule.itertuples():
        lines.append(f"| {r.model} | {r.pooled_pot:.3f}% | {r.margin_vs_incumbent:+.3f} | {r.folds_lower} of 4 | "
                     f"{'yes' if r.qualifies else 'no'} |")
    stays = winner == INCUMBENT
    lines += ["", "## The result", "",
              f"**Winner: `{winner}`.** {why}" + (" The incumbent stays." if stays else
                                                 f" It replaces the incumbent, pending Raúl's review and Brief 11."), "",
              f"Breakdown below compares `{shown[1]}` with `{INCUMBENT}` "
              + ("(the best challenger, shown although it did not qualify)" if stays else "(the winner)")
              + ", potential basis, nMAE in %.", "",
              "| Group | Hours | " + f"{INCUMBENT} | {shown[1]} | Difference |", "|---|---|---|---|---|"]
    for g, r in piv.iterrows():
        lines.append(f"| {g} | {int(r['hours']):,} | {r[INCUMBENT]:.2f} | {r[shown[1]]:.2f} | {r['diff']:+.2f} |")
    top = rule.iloc[0]
    caiso = pool["caiso_published"]
    if stays:
        plain = (f"No challenger met the rule, so the current model stays. The closest was `{top['model']}` at "
                 f"{top['pooled_pot']:.2f}% against the incumbent's {inc:.2f}% on the potential basis "
                 f"({top['margin_vs_incumbent']:+.2f} points, lower in {top['folds_lower']} of 4 folds; the rule needs "
                 f"0.15 points and 3 folds).")
    else:
        w = rule[rule["model"] == winner].iloc[0]
        plain = (f"`{winner}` met the rule: {w['pooled_pot']:.2f}% against the incumbent's {inc:.2f}% on the "
                 f"potential basis ({w['margin_vs_incumbent']:.2f} points lower, lower in {w['folds_lower']} of 4 folds).")
    plain += (f" CAISO's day-ahead forecast scores {caiso:.2f}% on the same hours and basis, so "
              + ("it is still ahead of every model here." if caiso < min(pool[m] for m in rule["model"].tolist() + [INCUMBENT])
                 else "at least one model here is ahead of it."))
    lines += ["", "## In plain words", "", plain, "",
              "## Limits", "",
              "- Validation folds only. A result here is not a test score; a later brief (11) freezes the winner and "
              "runs the one test after Raúl's review.",
              "- `curt_mwh` is partly circular (D27): CAISO measures curtailment against its own forecast, so the "
              "potential basis favors CAISO's forecast by construction in curtailed hours.",
              "- The tuning grids are those of the pre-registered plan; no grid was cut."]
    OUT_MD.write_text("\n".join(lines) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
