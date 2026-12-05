# Model comparison round: pre-registered plan (validation only)

Written on 2026-12-05 on branch `raul/model-comparison` (from `main` at `b2b5fe4`, which holds Decision D34), before any model code for this round exists. Source brief: `briefs/10_model_comparison.md`. This file is committed on its own before any model is fitted, so the rule below exists before any result does. No test row is read to train, tune or select anything in this round, and `final_test.py` is not run.

## Why this round

1. Our target is delivered output (EIA, after curtailment). CAISO forecasts what the sun can supply before curtailment. Scored on delivered output we lead CAISO on test (4.43% against 5.85%); scored on potential output (EIA plus `curt_mwh`) CAISO leads (3.54% against our 5.84%). The H2 secondary margin compares our delivered-basis error with 1.25 x CAISO's potential-basis error, so it is not like for like.
2. Curtailment is an operator decision that moves with demand and prices (24% of potential in April 2026, 7.6% over the window), not with weather. A weather model trained on delivered output learns it, which probably explains part of the +494 MW test bias.
3. The course (Chapters 5 and 7, Lectures 4 and 6) expects candidate models compared on the same validation folds, with the winner confirmed once on a locked test set. We compared 3 families; Capstone 1 promised "linear" and "random forest or gradient boosting".

## Decisions already made (Raúl, recorded before any code runs)

- The basis for choosing a model is potential output: actual = `eia_mw + curt_mwh`, the `actual_adjusted` column in the D27 score frame, on the D27 common hours.
- Switch rule: a challenger replaces the current frozen model only if it is lower in at least 3 of 4 folds AND lower pooled by at least 0.15 points, both on the potential basis. The current frozen model (HGB trained on delivered output, max_depth 5, absolute_error, 86 iterations) is the incumbent.
- Ties go to the simpler model. Simplicity order, simplest first: ols, ridge, tree, knn, rf, hgb. Among qualifying candidates take the lowest pooled error, unless a simpler qualifying candidate is within 0.05 points of it, then take the simpler one.
- Validation folds only. The test set is not touched in this brief.

How the rule is read in code: "lower" means a lower nMAE in % on the potential basis. "Lower pooled by at least 0.15 points" means incumbent pooled nMAE minus challenger pooled nMAE is 0.15 or more. In the validation round the incumbent is `hgb_del`, the incumbent's family and target refitted on each fold with settings from the inner split (as in `score_models`), since a frozen model fitted on all 763 days cannot be scored on its own training folds. If no candidate qualifies, the incumbent stays.

## Candidates

Every trainable family is fitted on two targets:
- delivered: `cf = eia_mw / capacity_mw` (the existing target), named `<family>_del`;
- potential: `cf_pot = (eia_mw + curt_mwh) / capacity_mw`, named `<family>_pot`. Fit rows with `curt_mwh` blank (D22 clock-change hours) are dropped from potential-target training only.

Common to all: the 20 `MAIN_FEATURES` (D28), the D29 folds (layout `winter104`), the same inner split for every choice (the last 10% of each training window after a 1-day gap), `random_state=0`, predictions clipped to 0 to 1 of capacity and multiplied by `capacity_mw`. Families that cannot take blanks get a median fill fitted on the training rows, as in `ridge_model`; HGB takes blanks as they are. The report will say which families needed the fill.

| Family | Model | Settings tuned on the inner split only |
|---|---|---|
| ols | `LinearRegression` after fill and standardize | none |
| ridge | `Ridge` after fill and standardize | alpha in `RIDGE_ALPHAS` (0.01 to 1000) |
| tree | `DecisionTreeRegressor` | max_depth in 3, 5, 8, 12; min_samples_leaf in 20, 40, 100 |
| knn | `KNeighborsRegressor` after fill and standardize | k in 5, 10, 20, 50; weights uniform or distance |
| rf | `RandomForestRegressor`, 300 trees | max_depth in 8, 12, None; min_samples_leaf in 5, 20, 40; max_features in 0.33, 1.0 |
| hgb | `HistGradientBoostingRegressor` | `HGB_GRID` and the iteration count via `tune_hgb`, exactly as the incumbent |

That is 12 trained candidates (6 families x 2 targets). The incumbent `hgb_del` must reproduce 4.02% pooled on the delivered basis.

Extra variant: after the table is complete, the single best family-and-target by pooled potential-basis nMAE is fitted once more without `capacity_mw` (`<best>_nocap`), because the D34 group-drop check showed removing it lowered the delivered-basis error by 0.31 points. It is judged by the same switch rule against the incumbent.

Time limit: if random forest tuning takes more than about 30 minutes in total, its grid is cut and the cut is reported.

References kept (not candidates): `climatology`, `persistence_d2`, `caiso_published`, `caiso_adjusted`.

## Metrics and scoring

- Hours: D27 common hours on the 4 validation blocks (4,508 hours). Each fold is scored on its own validation hours and pooled.
- Primary basis (potential): actual = `actual_adjusted`. Pooled nMAE, the 4 fold nMAEs, bias (MW), RMSE skill against persistence D-2 scored on the same basis, P95 overshoot.
- Secondary basis (delivered): actual = `actual`. Same metrics.
- `caiso_published` and `caiso_adjusted` are the same forecast, so on the potential basis they must give identical numbers; the code checks this.
- Breakdowns for the winner and the incumbent only, potential basis: season, month, day-2 cloud bucket, curtailed (`curt_mwh` above 1% of `capacity_mw`) against not.

## Reproduction checks (run first; stop if any differs by more than 0.01 points)

HGB pooled validation nMAE on the delivered basis 4.02%, folds 4.60, 3.12, 3.91, 4.47; ridge 4.70%; CAISO as published 4.51% and CAISO adjusted 2.75% pooled.

## Order of work and stop points

1. Commit this file alone ("Pre-register the model comparison round (validation only)"). No model code before that commit.
2. Task A, target check on training and validation fit rows: blanks in `curt_mwh`, share of hours curtailed (above 0 and above 1% of capacity), distribution of `cf_pot`, share above 1, correlation of `cf_pot` and `cf` with `clearsky_ghi / max(clearsky_ghi)` by month. Stop if more than 0.5% of hours have `cf_pot` above 1, or `cf_pot` is below `cf` in any hour by more than rounding.
3. Task B, the validation round, the leaderboard and the switch rule verdict. Stop and show Raúl before Task C.
4. Task C, backup power on the potential basis, from saved test predictions only (`data/processed/test_predictions.parquet`, `reports/final_results_test.csv`), descriptive, for the frozen models only. No model is refitted or scored on test.
5. Task D, bookkeeping: FAQ Decision D35, a section in `deck/capstone3/CAPSTONE3_NUMBERS.md`, one line in `CLAUDE.md`.

## Output files

- `src/comparison/` (new package, new files only; imports helpers from `src.modeling`, edits nothing there or in `src/processing/` or `src/evidence/`)
- `reports/model_comparison_target_check.csv` (Task A)
- `reports/model_comparison_validation.csv` (Task B, long format like `model_results_validation.csv` plus a `basis` column)
- `reports/model_comparison_decision.md` (Task B: the rule, the numbers, the winner, plain words)
- `reports/evidence_reserve_potential.csv` (Task C, post-hoc)
- `data/processed/model_comparison_oof.parquet` (per-hour predictions, not committed)
- Edits: `docs/DATA_FAQ.md` (D35), `deck/capstone3/CAPSTONE3_NUMBERS.md`, `CLAUDE.md`

Every new number is labeled "validation round, potential basis" or "post-hoc check". `reports/hypotheses.md`, `reports/final_model_spec.md` and every existing `reports/*.csv` and `reports/*.md` stay as they are; if a verdict looks affected, Raúl is told and the file is not changed. A later brief (11) freezes the winner and runs the one test, after Raúl reviews the verdict.
