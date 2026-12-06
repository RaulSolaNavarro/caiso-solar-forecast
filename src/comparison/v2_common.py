"""Shared loading for the Brief 11 Part 2 reports (round 2, final model v2): saved predictions only.

Reads data/processed/test_predictions_v2.parquet (written once by final_test_v2 --final-test-v2) and, for
the round-1 HGB shown next to it, data/processed/test_predictions.parquet (written by the round-1 test run).
Nothing is refitted and no model is rescored beyond these saved forecasts.
"""

from __future__ import annotations

import numpy as np
import pandas as pd

from src.comparison.common import BASES
from src.comparison.final_test_v2 import FINAL, OUT_CSV as RESULTS_V2, OUT_PRED as PRED_V2, metrics_v2
from src.modeling.reserve import PRED as PRED_V1, RESULTS as RESULTS_V1
from src.processing.build_hourly_table import ROOT

LABEL = "round 2, final model v2"
N_TEST = 2457
HGB1 = "hgb_round1"
TABLE_MODELS = [FINAL, HGB1, "ridge_pot", "caiso_published", "persistence_d2", "persistence_d1", "climatology"]
NAMES = {FINAL: "Final model v2 (random forest, potential output)", HGB1: "Round-1 model (HGB, delivered output)",
         "ridge_pot": "Straight-line model (ridge, potential output)", "caiso_published": "CAISO day-ahead",
         "persistence_d2": "Same as 2 days ago", "persistence_d1": "Same as yesterday (breaks the 10 a.m. rule)",
         "climatology": "Climatology (potential output)"}
REPORTS = ROOT / "reports"


def lab(basis: str) -> str:
    return f"{LABEL}, {basis} basis"


def load_test_v2() -> pd.DataFrame:
    """The 2,457 scored test hours with the v2 forecasts and the round-1 HGB (descriptive)."""
    if not PRED_V2.exists():
        raise SystemExit(f"{PRED_V2} not found: it is written by the one v2 test run (do not rerun it)")
    p = pd.read_parquet(PRED_V2)
    s = p[p["common"]].copy()
    v1 = pd.read_parquet(PRED_V1)
    v1 = v1[v1["common"]]
    if len(s) != N_TEST or not s.index.equals(v1.index):
        raise SystemExit("v2 and round-1 test hours differ")
    for c in ["actual", "actual_adjusted", "capacity_mw", "caiso_published", "persistence_d2"]:
        if not np.allclose(s[c], v1[c]):
            raise SystemExit(f"{c} differs between the v2 and round-1 prediction files")
    s[HGB1] = v1["hgb"]
    return s


def check_against_saved(s: pd.DataFrame) -> list[str]:
    """Recompute pooled nMAE from the saved predictions and compare with the two results files."""
    out = []
    r2 = pd.read_csv(RESULTS_V2)
    for m in [FINAL, "ridge_pot", "caiso_published", "persistence_d2"]:
        for b in BASES:
            want = float(r2[(r2["model"] == m) & (r2["basis"] == b) & (r2["metric"] == "nmae_pct")
                            & (r2["group"] == "all")]["value"].iloc[0])
            got = metrics_v2(s, m, b)["nmae_pct"]
            if abs(got - want) > 1e-3:
                raise SystemExit(f"{m} {b}: {got:.4f} against {want:.4f} in {RESULTS_V2.name}")
    r1 = pd.read_csv(RESULTS_V1)
    want = float(r1[(r1["model"] == "hgb") & (r1["metric"] == "nmae_pct") & (r1["group"] == "all")]["value"].iloc[0])
    got = metrics_v2(s, HGB1, "delivered")["nmae_pct"]
    if abs(got - want) > 1e-3:
        raise SystemExit(f"round-1 HGB delivered {got:.4f} against {want:.4f} in {RESULTS_V1.name}")
    out.append(f"saved predictions reproduce {RESULTS_V2.name} (4 models, 2 bases) and the round-1 HGB "
               f"{want:.4f}% in {RESULTS_V1.name}")
    return out
