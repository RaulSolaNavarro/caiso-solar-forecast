"""Brief 11 Part 3: evidence refresh for the final model v2 (validation folds only; no test row is read).

Run from the repo root:
    python -m src.comparison.v2_evidence

Same D29 folds, inner split and tuning as Brief 10 (src/comparison/candidates.run_fold, random forest grid),
same D27 common hours (4,508), potential basis primary (actual = eia_mw + curt_mwh), delivered secondary. The
only test number used is read from reports/final_results_test_v2.csv. Label: "round 2, final model v2,
validation folds" with its basis; every number is a post-hoc check.

  1. Input groups: rf_pot_nocap (19 inputs) and without each remaining D28 group in turn (day-2 weather, time
     and sun, recent output), each retuned on every fold. The full variant must reproduce the Brief 10
     out-of-fold predictions. Chapter 7 baselines on the potential target: training mean cf_pot; one-split tree
     (max_depth 1, min_samples_leaf 40) on the single input with the lowest inner-validation nMAE.
  2. Input ranking: share of cf_pot variance removed by the best single split per input, fold training rows
     (cf_pot present), mean of 4 folds (as D34).
  3. In-sample against out-of-sample: per fold, nMAE on the training rows and the validation hours; the frozen
     model (final_model_spec_v2.md) refitted on the 763 days and scored in-sample; the test value.
  4. Fitting graph: final inner split; max_depth 2, 3, 4, 6, 8, 12, None at the frozen min_samples_leaf 5 and
     max_features 1.0; nMAE on inner-fit and inner-validation rows. Depth 12 must reproduce the spec (3.300%).
  5. Fold spread: mean, min, max and sample standard deviation of the 4 fold nMAEs (Brief 10 out-of-fold
     predictions), final model, ridge_pot, CAISO, persistence D-2, both bases.

Writes reports/v2_evidence_input_groups.csv, v2_evidence_input_ranking.csv, v2_evidence_fit_gap.csv,
v2_evidence_fitting_graph.csv, v2_evidence_fold_spread.csv.
"""

from __future__ import annotations

import time

import numpy as np
import pandas as pd
from sklearn.tree import DecisionTreeRegressor

from src.comparison.candidates import make, run_fold
from src.comparison.common import BASES, OUT_OOF, REPORTS, SEASON, basis_metrics, load_all
from src.comparison.final_test_v2 import FEATURES, FINAL, FROZEN, OUT_CSV as RESULTS_V2
from src.evidence.input_groups import GROUPS, STUMP, variance_removed
from src.modeling.features import assert_no_leak
from src.modeling.final_test import final_masks
from src.modeling.folds import fold_masks
from src.modeling.models import nmae as cf_nmae

LAB = "round 2, final model v2, validation folds (post-hoc check)"
V2_GROUPS = {g: fs for g, fs in GROUPS.items() if g != "capacity"}
SEASONS = ["spring", "summer", "fall", "winter"]
DEPTHS = [2, 3, 4, 6, 8, 12, None]
SPEC_INNER = 3.300
OUT = {k: REPORTS / f"v2_evidence_{k}.csv" for k in ("input_groups", "input_ranking", "fit_gap", "fitting_graph",
                                                      "fold_spread")}


def pct(pred, y) -> float:
    return float(np.mean(np.abs(np.clip(pred, 0, 1) - np.asarray(y))) * 100)


def one_split(feat, fr) -> tuple[pd.Series, str]:
    m = fold_masks(feat["local_start"], fr)
    fit = feat["fit_row"] & feat["cf_pot"].notna()
    tr, i_fit, i_val = m["train"] & fit, m["inner_fit"] & fit, m["inner_val"] & fit
    val = m["val"] & feat["daylight"]
    y = feat["cf_pot"]
    sc = {f: cf_nmae(np.clip(DecisionTreeRegressor(**STUMP).fit(feat.loc[i_fit, [f]], y[i_fit])
                             .predict(feat.loc[i_val, [f]]), 0, 1), y[i_val].values) for f in FEATURES}
    best = min(sc, key=sc.get)
    p = DecisionTreeRegressor(**STUMP).fit(feat.loc[tr, [best]], y[tr]).predict(feat.loc[val, [best]])
    return pd.Series(np.clip(p, 0, 1), index=feat.index[val]), best


def main() -> None:
    t0 = time.time()
    print(f"Brief 11 Part 3 ({LAB}); training and validation rows only\n")
    df, feat, refs, folds = load_all()
    assert_no_leak(feat[FEATURES])
    assert sorted(f for fs in V2_GROUPS.values() for f in fs) == sorted(FEATURES)
    oof = pd.read_parquet(OUT_OOF)
    scored = oof[oof["common"]].copy()
    variants = {"all 19 inputs": FEATURES, **{f"without {g}": [f for f in FEATURES if f not in fs]
                                              for g, fs in V2_GROUPS.items()}}
    chosen, params_full = [], {}
    for name, fs in variants.items():
        parts = []
        for fr in folds.itertuples():
            cf, info = run_fold(feat, fr, "rf", "cf_pot", fs)
            parts.append(cf * feat.loc[cf.index, "capacity_mw"])
            p = {k: info[k] for k in ("max_depth", "min_samples_leaf", "max_features")}
            if name == "all 19 inputs":
                params_full[fr.fold] = p
            chosen.append(dict(variant=name, fold=fr.fold, **p))
            print(f"  fold {fr.fold} {name:<26} {len(fs):>2} inputs: {p}")
        scored[name] = pd.concat(parts).reindex(scored.index)
    diff = float((scored["all 19 inputs"] - scored[FINAL]).abs().max())
    print(f"\ncheck: all-19-inputs variant against the Brief 10 out-of-fold {FINAL}, largest difference {diff:.6f} MW")
    if diff > 0.01:
        raise SystemExit("STOP: the full variant does not reproduce the Brief 10 predictions")
    base_mean, base_split = [], []
    for fr in folds.itertuples():
        m = fold_masks(feat["local_start"], fr)
        tr, val = m["train"] & feat["fit_row"] & feat["cf_pot"].notna(), m["val"] & feat["daylight"]
        base_mean.append(pd.Series(float(feat.loc[tr, "cf_pot"].mean()), index=feat.index[val]))
        s, best = one_split(feat, fr)
        base_split.append(s)
        chosen.append(dict(variant="one_split baseline", fold=fr.fold, input=best))
        print(f"  fold {fr.fold} one-split baseline input: {best}")
    scored["mean_cf_pot baseline"] = pd.concat(base_mean).reindex(scored.index) * scored["capacity_mw"]
    scored["one_split baseline"] = pd.concat(base_split).reindex(scored.index) * scored["capacity_mw"]

    # 1. input groups
    names = list(variants) + ["mean_cf_pot baseline", "one_split baseline", "persistence_d2"]
    season = scored["local_start"].dt.month.map(SEASON)
    rows = []
    for b in BASES:
        full = basis_metrics(scored, "all 19 inputs", b)["nmae_pct"]
        full_s = {z: basis_metrics(scored[season == z], "all 19 inputs", b)["nmae_pct"] for z in SEASONS}
        for n in names:
            r = basis_metrics(scored, n, b)
            row = dict(variant=n, basis=b, inputs=len(variants.get(n, [])) or (1 if n.startswith("one") else 0),
                       hours=len(scored), nmae_pct=r["nmae_pct"], skill_vs_persistence_d2=r["skill_vs_persistence_d2"],
                       change_vs_full_pts=r["nmae_pct"] - full)
            for k in (1, 2, 3, 4):
                row[f"fold{k}_nmae_pct"] = basis_metrics(scored[scored["fold"] == k], n, b)["nmae_pct"]
            for z in SEASONS:
                row[f"change_{z}_pts"] = basis_metrics(scored[season == z], n, b)["nmae_pct"] - full_s[z]
            row["label"] = f"{LAB}, {b} basis"
            rows.append(row)
    groups = pd.DataFrame(rows).round(4)
    groups.to_csv(OUT["input_groups"], index=False)
    print("\n1. Input groups (change = variant minus all 19 inputs, points; positive: worse without it)")
    with pd.option_context("display.width", 250):
        print(groups.drop(columns="label").to_string(index=False))

    # 2. input ranking
    rr = []
    for fr in folds.itertuples():
        m = fold_masks(feat["local_start"], fr)
        tr = m["train"] & feat["fit_row"] & feat["cf_pot"].notna()
        for f in FEATURES:
            rr.append(dict(fold=fr.fold, input=f, share=variance_removed(feat.loc[tr, f], feat.loc[tr, "cf_pot"])))
    w = pd.DataFrame(rr).pivot(index="input", columns="fold", values="share")
    gof = {f: g for g, fs in V2_GROUPS.items() for f in fs}
    rank = pd.DataFrame({"input": w.index, "group": [gof[f] for f in w.index], "mean_share_variance_removed": w.mean(axis=1).values,
                         **{f"fold{k}_share": w[k].values for k in (1, 2, 3, 4)}})
    rank = rank.sort_values("mean_share_variance_removed", ascending=False).reset_index(drop=True)
    rank.insert(2, "rank", np.arange(1, len(rank) + 1))
    rank["label"] = f"{LAB}, potential target"
    rank = rank.round(4)
    rank.to_csv(OUT["input_ranking"], index=False)
    print("\n2. Input ranking on cf_pot (share of variance removed by the best single split, mean of 4 folds)")
    print(rank[["rank", "input", "group", "mean_share_variance_removed"]].to_string(index=False))

    # 3. in-sample against out-of-sample
    X = feat[FEATURES]
    gap = []
    for fr in folds.itertuples():
        m = fold_masks(feat["local_start"], fr)
        tr = m["train"] & feat["fit_row"] & feat["cf_pot"].notna()
        p = params_full[fr.fold]
        model = make("rf", p).fit(X[tr], feat.loc[tr, "cf_pot"])
        ptr = model.predict(X[tr])
        g = scored[scored["fold"] == fr.fold]
        gap.append(dict(row=f"fold {fr.fold}", settings=str(p), train_rows=int(tr.sum()),
                        train_nmae_pot_pct=pct(ptr, feat.loc[tr, "cf_pot"]), train_nmae_del_pct=pct(ptr, feat.loc[tr, "cf"]),
                        val_hours=len(g), val_nmae_pot_pct=basis_metrics(g, FINAL, "potential")["nmae_pct"],
                        val_nmae_del_pct=basis_metrics(g, FINAL, "delivered")["nmae_pct"]))
    fm = final_masks(feat["local_start"])
    fit = feat["fit_row"] & feat["cf_pot"].notna() & fm["train"]
    if int(fit.sum()) != 9129:
        raise SystemExit(f"frozen refit rows {int(fit.sum())}, expected 9,129")
    fz = make("rf", FROZEN[FINAL]).fit(X[fit], feat.loc[fit, "cf_pot"])
    pf = fz.predict(X[fit])
    r2 = pd.read_csv(RESULTS_V2)
    tv = lambda b: float(r2[(r2["model"] == FINAL) & (r2["basis"] == b) & (r2["metric"] == "nmae_pct")
                            & (r2["group"] == "all")]["value"].iloc[0])
    gap.append(dict(row="frozen model v2 (763 days)", settings=str(FROZEN[FINAL]), train_rows=int(fit.sum()),
                    train_nmae_pot_pct=pct(pf, feat.loc[fit, "cf_pot"]), train_nmae_del_pct=pct(pf, feat.loc[fit, "cf"]),
                    val_hours=len(scored), val_nmae_pot_pct=basis_metrics(scored, FINAL, "potential")["nmae_pct"],
                    val_nmae_del_pct=basis_metrics(scored, FINAL, "delivered")["nmae_pct"], test_hours=2457,
                    test_nmae_pot_pct=tv("potential"), test_nmae_del_pct=tv("delivered")))
    gap = pd.DataFrame(gap)
    gap["label"] = LAB + "; training error is in-sample on fit rows; the frozen row's validation figure is the pooled fold models"
    gap = gap.round(4)
    gap.to_csv(OUT["fit_gap"], index=False)
    print("\n3. In-sample against out-of-sample (nMAE %)")
    with pd.option_context("display.width", 250):
        print(gap.drop(columns="label").to_string(index=False))

    # 4. fitting graph on the final inner split
    i_fit = feat["fit_row"] & feat["cf_pot"].notna() & fm["inner_fit"]
    i_val = feat["fit_row"] & feat["cf_pot"].notna() & fm["inner_val"]
    fg = []
    for d in DEPTHS:
        p = {**FROZEN[FINAL], "max_depth": d}
        mdl = make("rf", p).fit(X[i_fit], feat.loc[i_fit, "cf_pot"])
        fg.append(dict(max_depth="None" if d is None else d, min_samples_leaf=p["min_samples_leaf"],
                       max_features=p["max_features"], inner_fit_rows=int(i_fit.sum()), inner_val_rows=int(i_val.sum()),
                       inner_fit_nmae_pct=pct(mdl.predict(X[i_fit]), feat.loc[i_fit, "cf_pot"]),
                       inner_val_nmae_pct=pct(mdl.predict(X[i_val]), feat.loc[i_val, "cf_pot"]),
                       frozen=d == FROZEN[FINAL]["max_depth"]))
    fg = pd.DataFrame(fg)
    fg["label"] = f"{LAB}, potential target, final inner split"
    fg = fg.round(4)
    at = float(fg[fg["frozen"]]["inner_val_nmae_pct"].iloc[0])
    print(f"\n4. Fitting graph, final inner split (check: frozen depth {at:.3f}% against spec {SPEC_INNER}%)")
    if abs(at - SPEC_INNER) > 0.0006:
        raise SystemExit("STOP: the fitting graph does not reproduce the spec")
    fg.to_csv(OUT["fitting_graph"], index=False)
    print(fg.drop(columns="label").to_string(index=False))

    # 5. fold spread
    sp = []
    for b in BASES:
        per = {m: [basis_metrics(scored[scored["fold"] == k], m, b)["nmae_pct"] for k in (1, 2, 3, 4)]
               for m in [FINAL, "ridge_pot", "caiso_published", "persistence_d2"]}
        for m, v in per.items():
            v = np.array(v)
            sp.append(dict(model=m, basis=b, fold1=v[0], fold2=v[1], fold3=v[2], fold4=v[3], mean=v.mean(), min=v.min(),
                           max=v.max(), std_sample=v.std(ddof=1),
                           folds_final_lower=None if m == FINAL else int((np.array(per[FINAL]) < v).sum()),
                           label=f"{LAB}, {b} basis"))
    sp = pd.DataFrame(sp).round(4)
    sp.to_csv(OUT["fold_spread"], index=False)
    print("\n5. Fold spread (nMAE %, Brief 10 out-of-fold predictions)")
    print(sp.drop(columns="label").to_string(index=False))
    print(f"\nwritten: {', '.join(p.relative_to(REPORTS.parent).as_posix() for p in OUT.values())}; "
          f"runtime {time.time() - t0:.0f} s")


if __name__ == "__main__":
    main()
