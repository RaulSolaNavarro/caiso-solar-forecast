# Final model specification, v2 (round 2)

Frozen before the v2 test run.

Written on 2026-12-05, before any test row was read by the v2 model. The test run is `python -m src.comparison.final_test_v2 --final-test-v2`, once (Brief 11). That script refuses to run if `reports/final_results_test_v2.csv` or `data/processed/test_predictions_v2.parquet` already exists, if this file, `reports/hypotheses_v2.md`, `src/comparison/`, `src/modeling/` or `src/processing/` has uncommitted or untracked changes, if the frozen-settings line below differs from the settings in the script, or if the settings chosen on the inner split differ from the frozen ones.

The round-1 model, spec, hypotheses and results (`reports/final_model_spec.md`, `reports/hypotheses.md`, `reports/final_results_test.csv`, `reports/reserve_test.csv`, Decision D31) are unchanged and stay as round 1.

## Code version

Built on commit `f1dd69a` (branch `raul/model-comparison`, the Brief 10 code and Decision D35). Frozen in the next commit on the same branch, which adds this file, `reports/hypotheses_v2.md` and `src/comparison/final_test_v2.py`. The test run prints the commit it ran on.

## Model

- Name: `rf_pot_nocap` (Brief 10, Decision D35).
- Family: random forest, scikit-learn `RandomForestRegressor`, 300 trees.
- Target: potential capacity factor, `cf_pot = (eia_mw + curt_mwh) / capacity_mw` (EIA hourly CISO solar with negatives set to 0, D15; `curt_mwh` from the CAISO curtailment files, D26; EIA 860M monthly nameplate, all CISO, D18 and D19). The prediction is clipped to 0 to 1 and multiplied by `capacity_mw` to give MW.
- Training rows: every fit row on Pacific dates 2024-03-08 to 2026-04-09 (763 days) with `curt_mwh` present: daylight (D20), EIA present, outside `wx_gap` (D17), `eia_deep_night_flag` False (D16). That is 9,129 hours; the 58 fit rows on the 5 clock-change days have `curt_mwh` blank (D22) and are left out.
- Blanks: taken as they are by the forest (scikit-learn 1.9.1); no fill.

## Features (D28, the 10 a.m. rule)

19 features, all known before 10:00 a.m. Pacific on the day before delivery. The 20 `MAIN_FEATURES` of round 1 without `capacity_mw`; `capacity_mw` is still used to turn the predicted share into MW.

1. Day-2 weather (capacity-weighted mean over the 39 weather points with a share above 0): `cloud_cover_previous_day2`, `shortwave_radiation_previous_day2`, `direct_radiation_previous_day2`, `diffuse_radiation_previous_day2`, `direct_normal_irradiance_previous_day2`, `temperature_2m_previous_day2`, `relative_humidity_2m_previous_day2`, `wind_speed_10m_previous_day2`, `precipitation_previous_day2`.
2. `csi_previous_day2`: day-2 GHI / clear-sky GHI, blank when clear-sky GHI is under 20 W/m2.
3. Calendar and sun: `hour`, `hour_sin`, `hour_cos`, `doy_sin`, `doy_cos`, `sun_elev`, `clearsky_ghi`.
4. EIA: `cf_lag48` (EIA at hour ending t minus 48 h / `capacity_mw` of hour t) and `cf_d2_daily` (mean EIA capacity factor of Pacific day D-2).

`assert_no_leak` runs before every fit. The 2 timing assumptions of D28 were checked with limits in D32. No lag of `curt_mwh` is used as a feature (its publication time is unknown, D28).

## Tuning

- Inner split, the same as round 1: the last 10% of the 763 training and validation days, 76 days from 2026-01-24 to 2026-04-09 (846 fit rows with `curt_mwh` present), after a 1-day gap (2026-01-23). Inner fit: 2024-03-08 to 2026-01-22 (8,273 rows).
- Grid (Brief 10, `src/comparison/candidates.py`): `max_depth` 8, 12 or None; `min_samples_leaf` 5, 20 or 40; `max_features` 0.33 or 1.0; 300 trees; `random_state=0`. Each grid point is fitted on the inner fit days and scored by nMAE of the clipped prediction against `cf_pot` on the inner validation days. Ties go to the first grid point.
- Inner-validation nMAE (%, potential target), best first:

| max_depth | min_samples_leaf | max_features | Inner nMAE |
|---|---|---|---|
| 12 | 5 | 1.0 | **3.300** |
| None | 5 | 0.33 | 3.302 |
| None | 5 | 1.0 | 3.303 |
| 12 | 5 | 0.33 | 3.312 |
| 8 | 5 | 1.0 | 3.341 |
| None | 20 | 1.0 | 3.381 |
| 12 | 20 | 1.0 | 3.382 |
| 8 | 20 | 1.0 | 3.388 |
| 8 | 5 | 0.33 | 3.439 |
| None | 20 | 0.33 | 3.444 |
| 12 | 20 | 0.33 | 3.448 |
| 8 | 20 | 0.33 | 3.481 |
| 12 | 40 | 1.0 | 3.490 |
| None | 40 | 1.0 | 3.490 |
| 8 | 40 | 1.0 | 3.492 |
| None | 40 | 0.33 | 3.560 |
| 12 | 40 | 0.33 | 3.563 |
| 8 | 40 | 0.33 | 3.586 |

- The top 3 settings are within 0.003 points of each other, so the choice among them is close to a tie. A second dry run reproduced the same choice exactly (2026-12-05).
- **Chosen: `max_depth` 12, `min_samples_leaf` 5, `max_features` 1.0, 300 trees.** Refit with these on all 9,129 training rows.
- Random seed: 0.

The line the script checks (do not edit without re-running the dry run):

`frozen-settings: rf_pot_nocap max_depth=12 min_samples_leaf=5 max_features=1.0; ridge_pot alpha=100.0`

## Comparison forecasts in the test run

- `ridge_pot`: ridge on the same target, rows and 19 features, median fill and standardize fitted on the training rows; alpha from `RIDGE_ALPHAS` on the same inner split. Inner nMAE (%): alpha 0.01 5.374, 0.1 5.374, 1.0 5.373, 10 5.365, **100 5.305**, 1000 5.681. **Chosen: alpha 100.** The straight-line model for H3.
- `climatology`: mean `cf_pot` by month and Pacific hour over the training rows (round 1 and Brief 10 used delivered output; here it uses the final model's target).
- `persistence_d2` and `persistence_d1`: EIA (delivered output) 48 and 24 hours earlier, the same on both bases. Persistence D-1 breaks the 10 a.m. rule and is shown for comparison only.
- `caiso_published`: CAISO day-ahead (NP15 + SP15 + ZP26). On the potential basis it equals `caiso_adjusted` of round 1. It is partly circular on that basis, because CAISO measures curtailment against its own forecast (D27).
- No other new model is scored on test. The round-1 HGB is shown next to the v2 model only from its saved round-1 predictions (`data/processed/test_predictions.parquet`), descriptively.

## Test hours

Pacific dates 2026-04-10 to 2026-10-17, D27 common hours: daylight, EIA, CAISO day-ahead and both persistence values present, outside the weather gap (D17), `curt_mwh` not null. 2,457 hours on 187 days, the same hours as round 1; the script stops if the count differs.

## Scoring

Two bases, every forecast scored against the same actual on each basis:
- Potential (primary): actual = `eia_mw + curt_mwh`.
- Delivered (secondary): actual = `eia_mw`.

Metrics as `src/modeling/score_models.py` (nMAE, MAE, RMSE, bias, P95 overshoot, P95 undershoot, MAPE, RMSE skill against persistence D-2 and against CAISO as published, P95 overshoot and undershoot against persistence D-2), plus the share of hours the forecast is too high; slices by month, season, Pacific hour, day-2 cloud bucket, and curtailed (`curt_mwh` above 1% of `capacity_mw`) against not. Every number is labeled "round 2, final model v2" with its basis.

## What changed from v1 and why

- Basis: model choice and the hypotheses moved from delivered output (EIA, after curtailment) to potential output (EIA plus `curt_mwh`), the quantity CAISO's day-ahead forecast is aimed at. Curtailment is an operator decision, not weather, and a model trained on delivered output learns it (Brief 10, Decision D35).
- How the model was chosen: in Brief 10, written down and committed before any model code (`reports/model_comparison_plan.md`, commit `2b9f718`). 6 families (ols, ridge, single tree, k nearest neighbors, random forest, HGB) on 2 targets each, plus the best without `capacity_mw`, on the D29 folds and D27 hours, settings on the inner split only. Switch rule: a challenger replaces the v1 model only if its potential-basis nMAE is lower in at least 3 of 4 folds AND lower pooled by at least 0.15 points; ties to the simpler model within 0.05 points.
- Verdict (`reports/model_comparison_decision.md`): `rf_pot_nocap` won. Validation, potential basis, pooled over 4,508 hours: 2.90% (folds 2.20, 2.85, 3.53, 3.18) against the v1 recipe's 5.83% (7.26, 3.55, 4.64, 7.76) and CAISO's 2.75% (2.24, 2.56, 3.03, 3.28). Like for like on the potential target it beat HGB (3.13%) in 4 of 4 folds.
- Model family: random forest instead of gradient-boosted trees; target `cf_pot` instead of `cf`; `capacity_mw` removed as a feature (D34: it behaves like a date the trees cannot extrapolate).
- What this costs on delivered output (validation): 4.44% against v1's 4.02% and CAISO's 4.51%; bias +763 MW against v1's -186 MW and CAISO's +761 MW.
- The validation numbers above come from per-fold models with per-fold settings (Brief 10). The frozen model is one refit on all 763 days with the settings above, so its test score is not expected to match them exactly.
- The test dates were scored once by the v1 model (D31), and that result is part of why Brief 10 was run. The v2 test is therefore a second look at dates already used once, not a fresh holdout, and is labeled that way.
