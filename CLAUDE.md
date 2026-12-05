# Project context for Claude Code

BUS 9430 team project: forecast hourly utility-scale solar output (MW) in the CAISO area one day ahead, using only information available before CAISO's 10 a.m. Pacific bid close. Read `README.md` for the problem, target variable, validation design and metrics. Read `data/raw/PULL_LOG.md` before using any raw file: it lists the checks, gaps and open issues for each source. `docs/DATA_FAQ.md` answers the common questions about the data (sources, time frames, limits, cleaning advice), `docs/DATA_DICTIONARY.md` describes every column, and `docs/DATA_HOWTO.md` has Python and R starter code. Keep them current when a file or a number changes.

## Rules

- Raw data lives in `data/raw/` (CSV and gzip CSV) and is committed so teammates can use it. Never edit a raw file by hand. Fix problems in code.
- Keep timestamps in UTC in raw files. Convert to Pacific in processing. Never shift a raw file to fix timing.
- Cleaned and merged tables go in `data/processed/`, which is not committed. Each teammate rebuilds their own.
- Never print, log or commit API keys. Keys live in `.env`.
- Do not choose model types before data exploration is done. Compare candidates on the same time-ordered folds.
- Split by time, never at random. Modeling window: 2024-03-08 to 2026-10-17 (954 days, set by the weather archive). The latest 20% (191 days, from 2026-04-10) is a locked test set. Do not tune on it.
- Never commit or push without Raúl's explicit OK in the current session. Before asking, show `git status`, the files and their sizes, the total size, and a proposed commit message. Work on a branch (not `main`), push the branch only, and let Raúl open the pull request.
- Raúl uses Windows and is new to Git and the terminal. Explain each step that changes anything in plain words.
- Write plain prose. No em dashes.

## Domain notes (keep these straight)

- **Power versus energy.** MW is power (a rate at one moment). MWh is energy (power over time). Our target is hourly solar output in MW, which is the average power in that hour, so for one hour it equals the MWh produced. Monthly totals in TWh (as in CAISO's renewables report) are energy and are not comparable to a MW peak. Example: 6.647 TWh in August 2026 is about 8,930 MW on average over 744 hours, against a peak near 24,000 MW.
- **Timestamps differ by source.** CAISO OASIS and Open-Meteo times line up with the sun. EIA's offset changes on 2025-12-02: before that, EIA label L holds the hour CAISO reports as ending at L minus 1 hour; from about 22:00 UTC that day, label L is the hour ending at L. Team rule (FAQ Decision D14): for labels before 2025-12-02 22:00 UTC the hour ending is L minus 1 hour, from that label on it is L; the hour ending 2025-12-02 21:00 UTC stays missing. Apply it in processing only. Do not use the old "L minus 1 hour for everything" rule. Why EIA changed and the exact hour are open (see PULL_LOG.md, "Correction 2026-11-07"). Open-Meteo radiation is the mean of the preceding hour.
- **Capacity and peak figures disagree, and the cause is not known.** August 2026: EIA 860M CISO solar nameplate 25,813 MW (all CISO) and 23,134 MW (California only); CAISO Key Statistics (July 2026) installed solar 23,920 MW as of Aug 5 and a peak of 23,367 MW on Aug 3; CAISO's August 2026 renewables report peak 23,896 MW; EIA hourly peak 20,852 MW; OASIS ACTUAL three-hub peak 19,616 MW. Scope and interval length differ and are unchecked. The team uses EIA 860M monthly nameplate, all CISO, as the divisor of error scores (FAQ Decisions D18 and D19), with a California-only score reported once as a check. This is a choice, not a finding that the figure is right. Always name the source and scope next to every capacity or peak figure.
- **Growth.** EIA 860M CISO solar nameplate grew from 20,547 MW (2024-01) to 26,035 MW (2026-09), about 27%. CAISO's own figures were 12,049 MW in July 2019 and 23,920 MW in August 2026. Scale errors by the capacity of the same month and the same scope as the target. The 860M list of CISO solar plants includes about 2.8 GW in Arizona and Nevada (2,778 MW nameplate, 2026-09). We assume the EIA hourly CISO series covers them too, which is not verified. Monthly 860M figures are preliminary, and the 2026-10 file is not published.
- **Bids.** A day-ahead bid is an offer of MW at a price for each hour of tomorrow. Solar owners base their quantity on a forecast. Misses are settled in the real-time market. Check CAISO's business practice manuals before stating bid detail in any deliverable.
- **Weather coverage.** Weather points are coordinates (the weather service returns the nearest model grid cell), not zip codes. There are 51 locations: 41 grid points and 10 cluster points chosen so that 95.8% of CISO solar nameplate is within 50 km of a point (September 2026). `weather_locations.csv` has a static capacity share per point.
- **Curtailment.** CAISO defines it as the shortfall of actual production against its own forecast, so it may include forecast error (our reading of the definition). EIA output is measured after curtailment.
- **Never state a number without a source.** If a figure is not in a file or a cited document, label it an estimate.

## Tasks

- Data pulls are done. How they were run, what they found and what is still open is in `data/raw/PULL_LOG.md`. To re-run: `python -m src.data_pull.run_all --start 2024-01-01 --end 2026-10-17` (needs the EIA key in `.env`).
- Processing (run from the repo root, in this order; FAQ Decisions D14 to D27):
  - `python -m src.processing.build_hourly_table` builds `data/processed/hourly_table.parquet` (22,896 rows, UTC hour ending, all flags and the `scorable` mask) and prints and saves `data/processed/build_report.txt`.
  - `python -m src.processing.score_references` writes the 4 reference scores for training and validation to `reports/reference_scores.csv`; add `--with-test` to also write `reports/reference_scores_test.csv` (reference forecasts only, never models).
  - `python -m src.processing.capstone2_numbers` recomputes every Capstone 2 deck number, old method against new rules, into `reports/capstone2_numbers_corrected.md`.
  - `python -m src.processing.deck_chart_data` writes `reports/deck_chart_data.csv`, the chart data for the deck (season profiles, monthly curtailment share, cloud buckets).
  - `python -m src.processing.deck_figures` draws the 2 charts for the 6-minute deck from `reports/deck_chart_data.csv` into `deck/capstone2/figures/`.
- Modeling (validation only, test locked; FAQ Decisions D28 to D30; run after `build_hourly_table`):
  - `python -m src.modeling.features` builds the 20-feature table under the 10 a.m. rule, prints each feature with its reason and runs `assert_no_leak`.
  - `python -m src.modeling.folds` prints the fold layouts and writes the chosen one (`winter104`) to `reports/folds.csv`.
  - `python -m src.modeling.score_models` fits every candidate on the 4 folds, saves `data/processed/oof_predictions.parquet`, writes `reports/model_results_validation.csv` and prints the pooled table with the 4 targets.
- Final test (FAQ Decision D31; the model and hypotheses are frozen in `reports/final_model_spec.md` and `reports/hypotheses.md`):
  - `python -m src.modeling.final_test` is a dry run: it refits on the 763 training and validation days, checks the frozen settings and reads no test row.
  - `python -m src.modeling.final_test --final-test` scores the locked test set. It runs once and has run (2026-11-07, commit `c242a1c`). Never run it again, never delete `reports/final_results_test.csv` to rerun it, and never change a frozen file or hypothesis because of a test result. If a bug turns up, tell Raúl.
  - `python -m src.modeling.reserve` turns the saved test errors into the backup-power estimate, `reports/reserve_test.csv`.
  - `python -m src.modeling.test_vs_validation` writes `reports/test_vs_validation.csv`; `python -m src.modeling.capstone3_figures` draws the 5 charts into `deck/capstone3/figures/` with their data in `reports/capstone3_*.csv`. Both read saved results only.
- Evidence checks (Brief 9, FAQ Decision D34; post-hoc, validation folds and saved predictions only, never scores on test): `python -m src.evidence.<name>` for `curtailment_split`, `cloud_by_curtailment`, `bootstrap`, `input_groups`, `capacity_check`, `fit_gap`, `fitting_graph` and `diagnostics`; results in `reports/evidence_*.csv`, charts in `deck/capstone3/figures/evidence_*.png`, slide numbers in `deck/capstone3/CAPSTONE3_NUMBERS.md`.
- Model comparison round (Brief 10, FAQ Decision D35; validation folds only, never scores on test; plan pre-registered in `reports/model_comparison_plan.md`): `python -m src.comparison.target_check` (potential target check, `reports/model_comparison_target_check.csv`), then `python -m src.comparison.validation_round` (12 candidates plus the best without capacity, potential basis primary, switch rule; `reports/model_comparison_validation.csv`, `reports/model_comparison_decision.md`, predictions in `data/processed/model_comparison_oof.parquet`). Winner `rf_pot_nocap`, not yet frozen or tested; backup power on the potential basis moved to Brief 11.
- Plan and owners: the project plan lives in the team's Google Sheet. Ask before changing task scope.
