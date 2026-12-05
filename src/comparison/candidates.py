"""Candidate families for the model comparison round (Brief 10). Validation only, test locked.

Every family is fitted per fold on that fold's training fit rows and predicts its validation daylight rows.
Settings are chosen on the inner split only (the last 10% of the training days after a 1-day gap, D29),
by the lowest inner-validation nMAE of the clipped capacity-factor prediction against the target being
trained. Ties in the grid go to the first grid point. Predictions are clipped to 0 to 1 of capacity.

Families in simplicity order (the tie rule of the switch rule uses this order):
  ols    median fill + standardize + LinearRegression; nothing tuned
  ridge  ridge_model / tune_ridge from src.modeling.models (RIDGE_ALPHAS), unchanged
  tree   DecisionTreeRegressor; max_depth 3, 5, 8, 12 x min_samples_leaf 20, 40, 100; takes blanks natively
  knn    median fill + standardize + KNeighborsRegressor; k 5, 10, 20, 50 x weights uniform, distance
  rf     RandomForestRegressor, 300 trees; max_depth 8, 12, None x min_samples_leaf 5, 20, 40 x
         max_features 0.33, 1.0; takes blanks natively
  hgb    tune_hgb / hgb_model from src.modeling.models, unchanged (the incumbent's recipe)
Median fill (fitted on the training rows inside the pipeline) is used by ols, ridge and knn, the families
that cannot take blanks (scikit-learn 1.9: trees and forests accept blanks, like HGB).
"""

from __future__ import annotations

import itertools

import numpy as np
import pandas as pd
from sklearn.ensemble import RandomForestRegressor
from sklearn.impute import SimpleImputer
from sklearn.linear_model import LinearRegression
from sklearn.neighbors import KNeighborsRegressor
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler
from sklearn.tree import DecisionTreeRegressor

from src.modeling.features import assert_no_leak, assert_tv_only
from src.modeling.folds import fold_masks
from src.modeling.models import SEED, hgb_model, nmae, ridge_model, tune_hgb, tune_ridge

FAMILIES = ["ols", "ridge", "tree", "knn", "rf", "hgb"]          # simplest first
FILLED = {"ols", "ridge", "knn"}
GRIDS = {
    "tree": {"max_depth": [3, 5, 8, 12], "min_samples_leaf": [20, 40, 100]},
    "knn": {"n_neighbors": [5, 10, 20, 50], "weights": ["uniform", "distance"]},
    "rf": {"max_depth": [8, 12, None], "min_samples_leaf": [5, 20, 40], "max_features": [0.33, 1.0]},
}
RF_TREES = 300


def make(family: str, params: dict):
    if family == "ols":
        return make_pipeline(SimpleImputer(strategy="median"), StandardScaler(), LinearRegression())
    if family == "ridge":
        return ridge_model(params["alpha"])
    if family == "tree":
        return DecisionTreeRegressor(random_state=SEED, **params)
    if family == "knn":
        return make_pipeline(SimpleImputer(strategy="median"), StandardScaler(), KNeighborsRegressor(**params))
    if family == "rf":
        return RandomForestRegressor(n_estimators=RF_TREES, random_state=SEED, n_jobs=-1, **params)
    if family == "hgb":
        return hgb_model(params)
    raise ValueError(family)


def tune(family: str, X_in, y_in, X_iv, y_iv) -> tuple[dict, dict]:
    """Settings chosen on the inner split only. Returns (params, {setting: inner nMAE %})."""
    if family == "ols":
        return {}, {}
    if family == "ridge":
        alpha, scores = tune_ridge(X_in, y_in, X_iv, y_iv)
        return {"alpha": alpha}, {f"alpha={a}": round(s * 100, 3) for a, s in scores.items()}
    if family == "hgb":
        params, log = tune_hgb(X_in, y_in, X_iv, y_iv)
        return params, {f"depth{d}_{l}": (round(s * 100, 3), it) for (d, l), (s, it) in log.items()}
    grid = GRIDS[family]
    best, log = None, {}
    for combo in itertools.product(*grid.values()):
        p = dict(zip(grid, combo))
        s = nmae(np.clip(make(family, p).fit(X_in, y_in).predict(X_iv), 0, 1), y_iv.values)
        log[",".join(f"{k}={v}" for k, v in p.items())] = round(s * 100, 3)
        if best is None or s < best[0]:
            best = (s, p)
    return best[1], log


def run_fold(feat: pd.DataFrame, fold_row, family: str, target: str, features: list[str]) -> tuple[pd.Series, dict]:
    """Fit one family on one fold and target ('cf' or 'cf_pot'). Rows with a blank target are dropped
    from training (curt_mwh blank on the D22 clock-change hours for cf_pot)."""
    assert_no_leak(feat[features])
    m = fold_masks(feat["local_start"], fold_row)
    fit = feat["fit_row"] & feat[target].notna()
    tr, inner_fit, inner_val = m["train"] & fit, m["inner_fit"] & fit, m["inner_val"] & fit
    val = m["val"] & feat["daylight"]
    for name, mask in [("training", tr), ("validation", val)]:
        assert_tv_only(feat[mask], f"fold {fold_row.fold} {name}")
    assert not (tr & m["val"]).any(), "training rows inside the validation block"
    X, y = feat[features], feat[target]
    params, log = tune(family, X[inner_fit], y[inner_fit], X[inner_val], y[inner_val])
    pred = make(family, params).fit(X[tr], y[tr]).predict(X[val])
    info = {**params, "train_rows": int(tr.sum()), "inner_fit_rows": int(inner_fit.sum()),
            "inner_val_rows": int(inner_val.sum()), "val_rows": int(val.sum()), "inner_nmae_pct": log}
    return pd.Series(np.clip(pred, 0, 1), index=feat.index[val]), info
