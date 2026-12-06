# Pre-registered hypotheses for the final model v2 (round 2)

Written on 2026-12-05, before any test row was read by the v2 model (`reports/final_model_spec_v2.md`). The test verdicts are filled in once, after the single run of `python -m src.comparison.final_test_v2 --final-test-v2`. No hypothesis or threshold changes after the test run, and a 'not supported' verdict stays.

The round-1 hypotheses and verdicts in `reports/hypotheses.md` (the v1 HGB model, delivered output, D31) are unchanged and are not re-opened. This file is a second, separate set for the v2 model.

## Basis

- **Potential basis (primary, decides each verdict):** actual = `eia_mw + curt_mwh`, the output before curtailment, which is what CAISO's day-ahead forecast is aimed at (Decision D35).
- **Delivered basis (reported next to it):** actual = `eia_mw`, the output after curtailment. It decides nothing, except as the secondary rule of H2.
- **Persistence D-2** repeats EIA output (delivered) from 48 hours earlier. It is the delivered-output guess on both bases; only the actual it is scored against changes. On the potential basis it therefore also misses all curtailment, which makes it an easier bar there.
- **CAISO:** CAISO day-ahead as published. On the potential basis it equals `caiso_adjusted` of round 1, which is partly circular, because CAISO measures curtailment against its own forecast (D27).
- nMAE is the mean absolute error divided by EIA 860M monthly nameplate, all CISO, in %. Skill is 1 minus RMSE / RMSE of persistence D-2, on the same basis. Overshoot = max(forecast minus actual, 0).
- Final model: `rf_pot_nocap`, the random forest on potential output without `capacity_mw`. Straight-line model: `ridge_pot`, on the same target and features.

## Hypotheses

Validation numbers: Brief 10 out-of-fold predictions (`reports/model_comparison_validation.csv`, `data/processed/model_comparison_oof.parquet`), 4 D29 folds, 4,508 D27 common hours on 374 days, per-fold models with per-fold settings. Pooled unless a fold is named.

| ID | Hypothesis | Test pass rule (potential basis) | Validation number, potential | Validation number, delivered | Validation verdict | Test verdict |
|---|---|---|---|---|---|---|
| H1 | Weather adds value | RMSE skill against persistence D-2 at least 0.30 | 0.637 (folds 0.685, 0.530, 0.586, 0.694) | 0.321 (folds 0.046, 0.499, 0.537, 0.313), reported | Supported | **Supported**: 0.642 (delivered 0.134, below 0.30) |
| H2 | Close to the pros | Primary: nMAE at most 1.25 x CAISO's, potential basis (published = adjusted here). Secondary: nMAE at most 1.25 x CAISO as published, both scored against delivered output. Supported if both hold, partly supported if only one holds | Primary: 2.90% vs 3.44% (1.25 x 2.75%), met; met in 4 of 4 folds | Secondary: 4.44% vs 5.63% (1.25 x 4.51%), met; met in 4 of 4 folds | Supported | **Supported**: primary met, 3.29% vs 4.43% (1.25 x 3.54%); secondary met, 6.13% vs 7.32% (1.25 x 5.85%) |
| H3 | Forest beats the straight-line model | nMAE below `ridge_pot`'s pooled | 2.90% vs 4.30%; lower in 4 of 4 folds | 4.44% vs 5.09%, reported | Supported | **Supported**: 3.29% vs 4.68% (delivered 6.13% vs 6.46%) |
| H4 | Clouds are where the error lives | nMAE in the 60 to 100% day-2 cloud bucket higher than in the 0 to 10% bucket (direction only; size reported) | 4.09% vs 2.37% (+1.72 points) | 4.80% vs 4.03% (+0.77 points), reported | Supported | **Supported**: 6.56% vs 2.24% (+4.32 points) (delivered 8.00% vs 5.46%, +2.54) |
| H5 | It shrinks the reserve | P95 overshoot at least 20% below persistence D-2's | 1,887 MW vs 3,642 MW (-48.2%) | 3,745 MW vs 4,169 MW (-10.2%), reported | Supported | **Supported**: 2,221 MW vs 3,689 MW (-39.8%) (delivered 5,584 MW vs 4,638 MW, +20.4%: above persistence D-2) |

## Stated before the test

- In validation the final model passes H5 on the potential basis (about 48% below persistence D-2) but does NOT pass it on the delivered basis (about 10.2% below, against the 20% bar). By fold on the delivered basis its P95 overshoot is +27.9%, -24.9%, -53.3% and -1.0% against persistence D-2, so in fold 1 it is worse than persistence D-2.
- H1 on the delivered basis is close: skill about 0.32 against the 0.30 bar, and 0.046 in fold 1 (spring 2025, when curtailment was high).
- On the potential basis CAISO is ahead in validation: 2.75% against 2.90% pooled, lower than the final model in folds 2 and 3. H2 asks only for "within 1.25 x", not for a lead.
- The test dates (Pacific 2026-04-10 to 2026-10-17, 2,457 hours) were scored once by the round-1 model (D31), and that result is part of why the model comparison (Brief 10) was run. The v2 test is a second look at dates already used once, and every test number is labeled "round 2, final model v2".
- The test has no winter, and spring and summer dominate it (D31).

No hypothesis or threshold changes after the test run, and a 'not supported' verdict stays.

## Plain reading of each test, for the deck

- H1: "the model beats repeating the output from 2 days earlier by a clear margin".
- H2: "the model's error is within a quarter of CAISO's own, on what CAISO forecasts and on what was delivered".
- H3: "the forest beats the straight-line model".
- H4: "cloudy days are harder".
- H5: "the worst over-forecasts are much smaller than repeating 2 days ago, so less backup is needed".
