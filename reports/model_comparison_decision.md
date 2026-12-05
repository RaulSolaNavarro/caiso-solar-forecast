# Model comparison round: decision (validation only)

Validation round, potential basis. Written by `python -m src.comparison.validation_round`. Plan and rule pre-registered in `reports/model_comparison_plan.md` (commit `2b9f718`) before any model code existed. No test row was read to train, tune or select anything, and `final_test.py` was not run.

## The rule (written before the run)

- Basis: potential output, actual = `eia_mw + curt_mwh` (`actual_adjusted`, D27), on the D27 common hours of the 4 D29 validation folds (4,508 hours).
- A challenger replaces the incumbent (`hgb_del`: HGB trained on delivered output, refitted per fold with settings from the inner split) only if it is lower in at least 3 of 4 folds AND lower pooled by at least 0.15 points.
- Ties go to the simpler model (ols, ridge, tree, knn, rf, hgb): among qualifying candidates take the lowest pooled error, unless a simpler qualifying candidate is within 0.05 points of it.

## The numbers

Incumbent `hgb_del`: 5.83% pooled, folds 7.26, 3.55, 4.64, 7.76 (potential basis).

| Model | Potential nMAE | Fold 1 | Fold 2 | Fold 3 | Fold 4 | Folds below incumbent | Delivered nMAE | Note |
|---|---|---|---|---|---|---|---|---|
| caiso_published | 2.75% | 2.24 | 2.56 | 3.03 | 3.28 | 4 | 4.51% | reference |
| caiso_adjusted | 2.75% | 2.24 | 2.56 | 3.03 | 3.28 | 4 | 4.51% | reference |
| rf_pot_nocap | 2.90% | 2.20 | 2.85 | 3.53 | 3.18 | 4 | 4.44% |  |
| rf_pot | 2.96% | 2.40 | 2.83 | 3.50 | 3.24 | 4 | 4.46% |  |
| hgb_pot | 3.13% | 2.46 | 2.94 | 3.59 | 3.69 | 4 | 4.70% |  |
| tree_pot | 3.42% | 2.95 | 3.10 | 4.02 | 3.75 | 4 | 4.79% |  |
| ols_pot | 4.26% | 3.36 | 3.31 | 5.52 | 5.23 | 3 | 5.15% |  |
| ridge_pot | 4.30% | 3.36 | 3.33 | 5.52 | 5.34 | 3 | 5.09% |  |
| knn_pot | 4.56% | 4.15 | 4.44 | 5.09 | 4.68 | 2 | 5.69% |  |
| rf_del | 5.51% | 6.84 | 3.52 | 4.84 | 6.78 | 3 | 3.86% |  |
| tree_del | 5.58% | 6.70 | 3.94 | 5.32 | 6.35 | 2 | 4.29% |  |
| hgb_del | 5.83% | 7.26 | 3.55 | 4.64 | 7.76 |  | 4.02% | incumbent |
| ols_del | 6.19% | 7.14 | 4.52 | 5.01 | 7.96 | 1 | 4.64% |  |
| ridge_del | 6.26% | 7.43 | 4.52 | 5.00 | 7.93 | 0 | 4.70% |  |
| knn_del | 6.94% | 8.91 | 4.72 | 4.96 | 8.89 | 0 | 5.27% |  |
| persistence_d2 | 7.75% | 8.07 | 5.10 | 7.61 | 10.37 | 0 | 6.60% | reference |
| climatology | 8.34% | 7.60 | 5.65 | 7.67 | 12.67 | 0 | 6.58% | reference |

Switch rule, every challenger:

| Challenger | Pooled | Points below incumbent | Folds lower | Qualifies |
|---|---|---|---|---|
| rf_pot_nocap | 2.900% | +2.932 | 4 of 4 | yes |
| rf_pot | 2.957% | +2.875 | 4 of 4 | yes |
| hgb_pot | 3.129% | +2.703 | 4 of 4 | yes |
| tree_pot | 3.415% | +2.417 | 4 of 4 | yes |
| ols_pot | 4.264% | +1.568 | 3 of 4 | yes |
| ridge_pot | 4.297% | +1.535 | 3 of 4 | yes |
| knn_pot | 4.559% | +1.273 | 2 of 4 | no |
| rf_del | 5.509% | +0.323 | 3 of 4 | yes |
| tree_del | 5.583% | +0.249 | 2 of 4 | no |
| ols_del | 6.188% | -0.356 | 1 of 4 | no |
| ridge_del | 6.258% | -0.426 | 0 of 4 | no |
| knn_del | 6.945% | -1.113 | 0 of 4 | no |

## The result

**Winner: `rf_pot_nocap`.** rf_pot_nocap has the lowest pooled error among qualifying candidates and no simpler qualifying candidate is within 0.05 points of it. It replaces the incumbent, pending Raúl's review and Brief 11.

Breakdown below compares `rf_pot_nocap` with `hgb_del` (the winner), potential basis, nMAE in %.

| Group | Hours | hgb_del | rf_pot_nocap | Difference |
|---|---|---|---|---|
| season=spring | 1,310 | 9.12 | 2.62 | -6.50 |
| season=summer | 1,274 | 3.76 | 2.18 | -1.58 |
| season=fall | 1,010 | 4.74 | 3.68 | -1.06 |
| season=winter | 914 | 5.22 | 3.45 | -1.77 |
| month=2025-03 | 36 | 12.16 | 3.68 | -8.48 |
| month=2025-04 | 383 | 9.34 | 2.63 | -6.71 |
| month=2025-05 | 434 | 6.98 | 2.13 | -4.85 |
| month=2025-06 | 420 | 4.65 | 1.65 | -3.00 |
| month=2025-07 | 434 | 3.97 | 2.12 | -1.85 |
| month=2025-08 | 420 | 2.64 | 2.76 | +0.13 |
| month=2025-09 | 364 | 4.70 | 4.29 | -0.41 |
| month=2025-10 | 341 | 5.44 | 2.91 | -2.53 |
| month=2025-11 | 305 | 3.99 | 3.80 | -0.19 |
| month=2025-12 | 307 | 4.23 | 3.95 | -0.27 |
| month=2026-01 | 310 | 3.95 | 2.98 | -0.97 |
| month=2026-02 | 297 | 7.58 | 3.41 | -4.17 |
| month=2026-03 | 348 | 9.86 | 2.63 | -7.23 |
| month=2026-04 | 109 | 13.50 | 4.16 | -9.34 |
| cloud_d2=0-10 | 2,540 | 5.59 | 2.37 | -3.22 |
| cloud_d2=10-30 | 899 | 6.17 | 3.24 | -2.93 |
| cloud_d2=30-60 | 663 | 6.43 | 3.73 | -2.70 |
| cloud_d2=60-100 | 406 | 5.62 | 4.09 | -1.53 |
| curtailed=no | 2,344 | 3.66 | 3.08 | -0.58 |
| curtailed=yes | 2,164 | 8.19 | 2.70 | -5.48 |

## In plain words

`rf_pot_nocap` met the rule: 2.90% against the incumbent's 5.83% on the potential basis (2.93 points lower, lower in 4 of 4 folds). CAISO's day-ahead forecast scores 2.75% on the same hours and basis, so it is still ahead of every model here.

## Limits

- Validation folds only. A result here is not a test score; a later brief (11) freezes the winner and runs the one test after Raúl's review.
- `curt_mwh` is partly circular (D27): CAISO measures curtailment against its own forecast, so the potential basis favors CAISO's forecast by construction in curtailed hours.
- The tuning grids are those of the pre-registered plan; no grid was cut.
