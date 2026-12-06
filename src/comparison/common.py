"""Shared loading, targets and metrics for the model comparison round (Brief 10, validation only).

Labels: every number from this package is "validation round, potential basis" (or delivered basis, the
secondary one), or "post-hoc check" for Task C. No test row is read to train, tune or select anything.

Two targets for the trainable families:
  del   cf     = eia_mw / capacity_mw                (the existing target, D15)
  pot   cf_pot = (eia_mw + curt_mwh) / capacity_mw   (potential output; rows with curt_mwh blank, D22, dropped)

Two scoring bases on the D27 common hours:
  potential (primary)  actual = actual_adjusted = EIA + curt_mwh
  delivered (secondary) actual = actual = EIA
Every forecast, including CAISO published and adjusted, is scored against the same actual on a basis, so
caiso_published and caiso_adjusted must give identical numbers on each basis.
"""

from __future__ import annotations

import numpy as np
import pandas as pd

from src.modeling.features import assert_tv_only, build_features, load_tv_table
from src.modeling.folds import DEFAULT_LAYOUT, fold_table
from src.processing.build_hourly_table import PROCESSED, ROOT
from src.processing.score_references import score_frame

LABEL_VAL = "validation round, potential basis"
BASES = {"potential": "actual_adjusted", "delivered": "actual"}
TARGETS = {"del": "cf", "pot": "cf_pot"}
OUT_OOF = PROCESSED / "model_comparison_oof.parquet"
REPORTS = ROOT / "reports"
SEASON = {12: "winter", 1: "winter", 2: "winter", 3: "spring", 4: "spring", 5: "spring",
          6: "summer", 7: "summer", 8: "summer", 9: "fall", 10: "fall", 11: "fall"}
CURT_SHARE = 0.01
CLOUD_BINS = [-1, 10, 30, 60, 101]
CLOUD_LABELS = ["0-10", "10-30", "30-60", "60-100"]
N_VAL = 4508


def load_all() -> tuple[pd.DataFrame, pd.DataFrame, pd.DataFrame, pd.DataFrame]:
    """Training and validation rows only: (table, features with both targets, score frame, folds)."""
    df = load_tv_table()
    assert_tv_only(df, "model comparison")
    feat = build_features(df)
    feat["curt_mwh"] = df["curt_mwh"]
    feat["cf_pot"] = (df["eia_mw"] + df["curt_mwh"]) / df["capacity_mw"]
    refs = score_frame(df, "d14", "clipped")
    folds = fold_table(DEFAULT_LAYOUT)
    saved = pd.read_csv(REPORTS / "folds.csv")
    if saved["val_start"].tolist() != folds["val_start"].astype(str).tolist():
        raise SystemExit("reports/folds.csv does not match layout winter104")
    return df, feat, refs, folds


def basis_metrics(g: pd.DataFrame, model: str, basis: str) -> dict[str, float]:
    """nMAE, bias, RMSE, RMSE skill vs persistence D-2 and P95 overshoot, all against the basis actual."""
    a = g[BASES[basis]]
    err = g[model] - a
    p2 = g["persistence_d2"] - a
    rmse = float(np.sqrt((err ** 2).mean()))
    p95 = float(err.clip(lower=0).quantile(0.95))
    p95_p2 = float(p2.clip(lower=0).quantile(0.95))
    return {"nmae_pct": float((err.abs() / g["capacity_mw"]).mean() * 100),
            "bias_mw": float(err.mean()), "rmse_mw": rmse,
            "skill_vs_persistence_d2": 1 - rmse / float(np.sqrt((p2 ** 2).mean())),
            "p95_overshoot_mw": p95, "p95_vs_persistence_d2_pct": (p95 / p95_p2 - 1) * 100}


def groupings(scored: pd.DataFrame) -> dict[str, pd.Series]:
    ls = scored["local_start"]
    return {"season": ls.dt.month.map(SEASON),
            "month": ls.dt.strftime("%Y-%m"),
            "cloud_d2": pd.cut(scored["cloud_cover_previous_day2"], CLOUD_BINS, labels=CLOUD_LABELS).astype(str),
            "curtailed": pd.Series(np.where(scored["curt_mwh"] > CURT_SHARE * scored["capacity_mw"], "yes", "no"),
                                   index=scored.index)}
