# CAISO Day-Ahead Solar Forecasting

Team project for BUS 9430, Business Analytics Project Management (Baruch College, Zicklin School of Business, Fall 2026).

## Start here: decks, primer and documents

Web links open in your browser. File links (PowerPoint, PDF, Markdown) open on GitHub, where you can read them or press Download. The PDFs are for reading. Slides go to the professor as PowerPoint or Google Slides.

### Presentations

| Title | What it is | Open |
|---|---|---|
| Capstone 3, 6-minute deck, round 2 (current) | The deck we present on Dec 14, 2026 (Models and Results). 8 slides, all 5 of us speaking; speaker names and timing are in the notes: business issue and hypotheses, how validation picked the model, the scoreboard, the five verdicts, clouds, backup power and dollars, limits. | [PowerPoint](deck/capstone3/Capstone3_Deck_6min_round2.pptx) · [PDF](deck/capstone3/Capstone3_Deck_6min_round2.pdf) |
| Capstone 3, backup slides, round 2 (current) | 19 slides for the question period: model comparison, round 1 against the final model, both yardsticks, bootstrap ranges, bias, inputs, overfitting, backup power, dollar size, the saved-first sequence, limits and sources. Use them to answer questions, not to present. | [PowerPoint](deck/capstone3/Capstone3_Backup_round2.pptx) · [PDF](deck/capstone3/Capstone3_Backup_round2.pdf) |
| Capstone 3, 6-minute deck, Round 1 (superseded, kept as history) | The round-1 version (gradient-boosted trees, commit `c242a1c`): how we tested, the one test run, the five verdicts, clouds, backup power, limits. Current version: the round-2 rows above. | [Web](https://raulsolanavarro.github.io/caiso-solar-forecast/deck/capstone3/Capstone3_Deck_6min.html) · [PowerPoint](deck/capstone3/Capstone3_Deck_6min.pptx) · [PDF](deck/capstone3/Capstone3_Deck_6min.pdf) |
| Capstone 3, backup slides, Round 1 (superseded, kept as history) | The round-1 version. Current version: the round-2 rows above. 12 slides for the question period after the talk: three sample days, error by month, practice runs against the test, why CAISO adjusted is partly circular, the 20 inputs, backup power detail, the dollar figure, limits and sources. Use them to answer questions, not to present. | [Web](https://raulsolanavarro.github.io/caiso-solar-forecast/deck/capstone3/Capstone3_Backup.html) · [PowerPoint](deck/capstone3/Capstone3_Backup.pptx) · [PDF](deck/capstone3/Capstone3_Backup.pdf) |
| Capstone 2, 6-minute deck | The 7-slide deck we present on Nov 16: the business problem, the data we pulled, how we prepare it, what the data shows, quality and delivery risks. Speaker names and timing are in the notes. | [Web](https://raulsolanavarro.github.io/caiso-solar-forecast/deck/capstone2/short/) · [PowerPoint](deck/capstone2/short/Capstone2_Deck_6min.pptx) · [PDF](deck/capstone2/short/Capstone2_Deck_6min.pdf) |
| Capstone 2, full deck | The 20-slide version with a Q&A backup section (extra solar, grid protection, why solar and not demand, what a solar miss is worth), the data dictionary and sources. Use it to answer questions, not to present. | [Web](https://raulsolanavarro.github.io/caiso-solar-forecast/deck/capstone2/) · [PowerPoint](deck/capstone2/Capstone2_Deck.pptx) · [PDF](deck/capstone2/Capstone2_Deck.pdf) |
| Capstone 1, 6-minute deck | The issue-selection deck we presented on Oct 19. | [Web](https://raulsolanavarro.github.io/caiso-solar-forecast/deck/short/) · [PDF](deck/short/Capstone1_6min_deck.pdf) |
| Capstone 1, full deck | The longer Capstone 1 version. | [Web](https://raulsolanavarro.github.io/caiso-solar-forecast/deck/) · [PDF](deck/Capstone1_Deck.pdf) |

### Plain-language guides

| Title | What it is | Open |
|---|---|---|
| Solar Power, Explained (primer) | A guide for readers with no energy or analytics background. It covers how the grid works, why the day-ahead plan matters, what a forecast miss costs in watts and dollars, what happens to extra solar, and quick answers to likely questions. | [Web](https://raulsolanavarro.github.io/caiso-solar-forecast/docs/solar-primer.html) · [PDF](docs/Solar_Primer.pdf) |

### Data documents

| Title | What it is | Open |
|---|---|---|
| Data FAQ | Where each file comes from, why we use it, its limits, the team decisions (for example D14, the EIA timestamp rule) and advice on cleaning and merging. | [docs/DATA_FAQ.md](docs/DATA_FAQ.md) |
| Data dictionary | Every file and every column, with units and time zones. | [docs/DATA_DICTIONARY.md](docs/DATA_DICTIONARY.md) |
| Data how-to | Starter code in Python and R to load, align and merge the raw files. | [docs/DATA_HOWTO.md](docs/DATA_HOWTO.md) |
| Data pull brief | The instructions used to pull the raw data. | [docs/DATA_PULL_BRIEF.md](docs/DATA_PULL_BRIEF.md) |
| Data file list | Raw file names, row counts and date ranges. | [data/README.md](data/README.md) |
| Pull log | How each file was pulled, the checks run, the gaps found and the open issues. | [data/raw/PULL_LOG.md](data/raw/PULL_LOG.md) |

### Numbers and project papers

| Title | What it is | Open |
|---|---|---|
| Capstone 3 numbers | Every number on the Capstone 3 slides, with its source and a plain caveat. | [deck/capstone3/CAPSTONE3_NUMBERS.md](deck/capstone3/CAPSTONE3_NUMBERS.md) |
| Capstone 2 numbers | Every figure on the Capstone 2 slides, with where it comes from and how to recompute it. | [deck/capstone2/CAPSTONE2_NUMBERS.md](deck/capstone2/CAPSTONE2_NUMBERS.md) |
| Corrected reference scores | The persistence and CAISO scores after the EIA timestamp fix, on training and validation days and on the test days. | [reports/capstone2_numbers_corrected.md](reports/capstone2_numbers_corrected.md) · [validation scores](reports/reference_scores.csv) · [test scores](reports/reference_scores_test.csv) |
| Deck chart data | The data behind the Capstone 2 charts. Run `python -m src.processing.deck_figures` to redraw them. | [reports/deck_chart_data.csv](reports/deck_chart_data.csv) |
| Task 1 memo | Problem statement and success metrics. | [docs/BUS9430_Task1_Problem_Statement_and_Success_Metrics.docx](docs/BUS9430_Task1_Problem_Statement_and_Success_Metrics.docx) |
| Task 2 memo | Data source list and access plan. | [docs/BUS9430_Task2_Data_Source_List_and_Access_Plan.docx](docs/BUS9430_Task2_Data_Source_List_and_Access_Plan.docx) |
| Project plan | The team plan, task list and risk register (Google Sheet, team access). | [Open the sheet](https://docs.google.com/spreadsheets/d/1j9riW3-3rDPhrW06x4MkVA4tCawg1OwqKfDuPlwNWjc/edit) |

Models and results notebook (read-only, runs in about a minute): [notebooks/Capstone3_Models_and_Results.ipynb](notebooks/Capstone3_Models_and_Results.ipynb)

## The business problem

California's grid operator, CAISO, plans tomorrow's power supply today. Bids close at 10:00 a.m. Pacific the day before, and the market results come out at about 1:00 p.m. Solar is a large share of that plan, and how much it delivers depends on tomorrow's weather.

If the solar forecast is too high, operators count on power that never arrives and buy backup at the last minute. If it is too low, they line up gas plants and reserves they do not need, and in spring they may have to curtail solar the grid cannot absorb. Every megawatt (MW) the forecast misses has to be covered by gas plants, batteries, or imports. A better day-ahead solar forecast shrinks that gap.

## What we forecast (the target variable)

Hourly utility-scale solar output in the CAISO area, in MW, as measured by the U.S. Energy Information Administration (EIA). It is how much power solar plants actually produce each hour. It is not electricity demand.

## Why solar output and not demand

Grid operators plan around net load, which is total demand minus wind and solar generation (EIA definition). CAISO already forecasts demand, and that is a separate problem. Solar is the weather-driven part of the equation, so it is where a better forecast changes the plan. We forecast the solar side and compare ourselves with CAISO's own day-ahead solar forecast.

CAISO is the balancing authority for about 80% of California's electricity demand. It operates the grid and the wholesale markets. It does not own power plants.

## Scope

- Solar generation only (utility-scale, so rooftop solar is mostly excluded from the hourly data)
- CAISO balancing area only (EIA respondent code `CISO`). The EIA 860M list of CISO solar plants includes some plants in Arizona and Nevada (about 2.8 GW of nameplate in September 2026). We assume the hourly CISO series covers them too, which is not verified.
- Day-ahead horizon only, using only information available before the 10:00 a.m. Pacific bid close
- Modeling window: 2024-03-08 to 2026-10-17 (954 days). EIA and CAISO data start on 2024-01-01, but the weather forecast archive has every variable for both forecast offsets only from 2024-03-08.

## Data

| Role | Source | What we use it for |
|---|---|---|
| Y (known outcome) | EIA Hourly Electric Grid Monitor, API v2 (respondent CISO, fuel SUN) | Actual hourly solar generation. Timestamps need an alignment rule (see Known limits). |
| X (inputs) | Open-Meteo Previous Runs API, model `ecmwf_ifs025`, 51 locations (41 grid points plus 10 plant-cluster points) | Weather forecasts made 1 and 2 days before each hour. The main model uses the day-2 forecast, which is published before the bid close. Day 1 is only a labeled comparison. Plan Task 6 sets the offset. |
| Benchmark | CAISO OASIS (report SLD_REN_FCST, market run DAM) | CAISO's day-ahead solar forecast by trading hub (NP15, SP15, ZP26), scored against Y, never used for training |
| Backup actuals | CAISO OASIS (same report, market run ACTUAL) | CAISO's own actual solar by hub. Used for the timing check and as a backup series. |
| Capacity | EIA Form 860M, monthly, 2024-01 to 2026-09 | CISO solar generators with nameplate capacity and location, used to normalize errors and to place weather points |
| Curtailment | CAISO Production and Curtailments workbooks (2024 to 2025) and Daily Renewable Report pages (2025-06 on) | Hours where solar was curtailed, so we can flag days when output is below what the sun could produce |

Open-Meteo data is licensed CC BY 4.0. Cite "Weather data by Open-Meteo.com" in any published report or deck.

Raw source files are saved in `data/raw/` and committed, so every teammate starts from the same copy. Cleaned and merged tables in `data/processed/` are not committed. See `data/README.md` for the file list and `data/raw/PULL_LOG.md` for how each file was pulled, the checks run, the gaps found and the open issues.

New to the data? Start with `docs/DATA_FAQ.md` (where each file comes from, why we use it, its limits, and advice on cleaning and merging), `docs/DATA_DICTIONARY.md` (every file and column) and `docs/DATA_HOWTO.md` (starter code in Python and R).

## Load the data in Python

Raw files are public on GitHub, so you can read them straight into pandas without cloning anything:

```python
import pandas as pd

BASE = "https://raw.githubusercontent.com/RaulSolaNavarro/caiso-solar-forecast/main/data/raw/"
df = pd.read_csv(BASE + "<file name>.csv")        # .csv.gz files read the same way
```

The exact file names, row counts and date ranges are listed in `data/README.md`. The same steps in R, with retries and a merge example, are in `docs/DATA_HOWTO.md`. From a local clone you can also use `src/load_data.py`, which reads from GitHub or from your local `data/raw/` folder. GitHub can take a few minutes to show a newly pushed file.

## Approach

We do not fix the model types in advance. The steps are:

1. Build two reference forecasts: persistence (same hour yesterday) as the floor to beat, and CAISO's own day-ahead forecast as the benchmark.
2. Explore and profile the data.
3. Choose candidate models based on what the data shows, then compare them on the same time-ordered validation folds.
4. Pick the final model on validation results and score it once on a locked test set.

## Validation

The data is split in time order, in whole days, so models never see the answers they are graded on. Every model and both reference forecasts use the same window (2024-03-08 to 2026-10-17) so their scores compare.

- The latest 20% of days (191 days, 2026-04-10 to 2026-10-17) is the locked test set. It has no winter.
- The earlier 80% is used for training and for four rolling validation folds of about three months each, with a gap of at least one day between training and validation.

## Success metrics

- Normalized MAE (MAE divided by installed solar capacity, daylight hours only), target at most 1.25 times CAISO's own error
- RMSE skill score vs persistence: 1 minus (model RMSE / persistence RMSE), target at least 0.30
- P95 overshoot in MW: the forecast-minus-actual overshoot exceeded in only 5% of daylight hours, target at least 20% below persistence
- MAPE, reported only on hours above 5% of capacity

Targets are starting points and get rechecked once the baseline exists. See `docs/` for the full memo.

## Results so far (validation only)

These scores were used to choose the model before the test set was touched; the test results follow in the next section. They are pooled scores over the 4 validation folds (FAQ Decision D29: 2025-03-29 to 2026-04-09, 374 days, 4,508 daylight hours, the D27 common hours). Error is divided by EIA 860M monthly nameplate, all CISO. Persistence uses EIA 48 hours earlier (D-2), the fair version for the 10 a.m. bid close. On these hours the nMAE targets are 3.44% (1.25 times CAISO adjusted) and 5.63% (1.25 times CAISO as published).

| Forecast | nMAE | Skill vs persistence D-2 | P95 overshoot (vs D-2) | P95 undershoot (vs D-2) | MAPE | Bias | Targets met (adj / pub / skill / P95) |
|---|---|---|---|---|---|---|---|
| Persistence D-2 (reference) | 6.60% | 0.000 | 4,169 MW | 4,158 MW | 19.3% | -23 MW | no / no / no / no |
| CAISO as published (reference) | 4.51% | 0.333 | 3,585 MW (-14.0%) | 1,007 MW (-75.8%) | 11.5% | +761 MW | no / yes / yes / no |
| CAISO adjusted for curtailment (reference) | 2.75% | 0.623 | 1,621 MW (-61.1%) | 1,486 MW (-64.3%) | 8.0% | +25 MW | yes / yes / yes / yes |
| Climatology (floor) | 6.58% | 0.069 | 4,816 MW (+15.5%) | 3,040 MW (-26.9%) | 20.9% | +95 MW | no / no / no / no |
| Ridge (dropped) | 4.70% | 0.391 | 2,638 MW (-36.7%) | 2,306 MW (-44.5%) | 13.8% | -68 MW | no / yes / yes / yes |
| **Gradient-boosted trees (carried forward)** | **4.02%** | **0.473** | **2,033 MW (-51.2%)** | **2,253 MW (-45.8%)** | **10.0%** | **-186 MW** | **no / yes / yes / yes** |
| Trees with day-1 weather (comparison only, breaks the 10 a.m. rule) | 3.87% | 0.496 | 1,935 MW (-53.6%) | 2,216 MW (-46.7%) | 9.4% | -232 MW | no / yes / yes / yes |

- The trees meet 3 of the 4 targets. They miss 1.25 times CAISO adjusted (4.02% against 3.44%), and part of that gap is by construction, because CAISO measures curtailment against its own forecast.
- Their lead over CAISO as published comes from spring and curtailed hours: CAISO forecasts output before curtailment, EIA measures it after. In hours without curtailment CAISO scores 2.97% and the trees 3.58%.
- Respecting the 10 a.m. rule costs about 0.15 points (4.02% against 3.87% with day-1 weather).
- Details, per fold and by season, hour, cloud cover and curtailment: `reports/model_results_validation.csv`, FAQ Decisions D28 to D30. Re-run: `python -m src.modeling.score_models`.
- The gradient-boosted trees above were the round-1 model. The model comparison round (FAQ Decision D35, validation only) replaced them with a random forest on potential output; its test results are in "Results on the locked test set, round 2" below.

## Results on the locked test set, round 2 (current)

Final model v2: random forest on potential output without `capacity_mw` (`rf_pot_nocap`; `reports/final_model_spec_v2.md`), frozen in commit `aaf4319` and tested once on the same 2,457 test hours as round 1 (FAQ Decision D36). Potential basis: actual = EIA + `curt_mwh` (primary, decides the hypotheses). Delivered basis: actual = EIA. The test dates were scored once in round 1, so this is a second look, not a fresh holdout. Every number below is copied from the "Round 2: final model v2" section of [deck/capstone3/CAPSTONE3_NUMBERS.md](deck/capstone3/CAPSTONE3_NUMBERS.md), which gives the source file of each.

| Number | Value | Basis |
|---|---|---|
| Final model v2, test error | 3.29% | potential |
| CAISO day-ahead, test error | 3.54% | potential |
| Lead over CAISO, test | +0.26 points; 95% interval -0.01 to +0.52 (single days), +0.001 to +0.64 (7-day blocks). Borderline: not clearly distinguishable from zero | potential |
| Final model v2 and CAISO, delivered output | 6.13% against 5.85%; CAISO better by 0.28 points (-0.61 to +0.06); round 1 scored 4.43% here | delivered |
| Bias, test | -53 MW (potential); +1,293 MW (delivered; forecast too high in 78% of hours) | both |
| Backup for today's fleet, 95% of hours | v2 2,260 MW; CAISO 1,980; same as 2 days ago 3,700 | potential |
| Backup for today's fleet, 95% of hours | v2 5,770 MW; CAISO 5,890; same as 2 days ago 4,790 | delivered |

| Hypothesis (`reports/hypotheses_v2.md`) | Test result | Verdict |
|---|---|---|
| H1 skill vs same as 2 days ago | 0.642 (potential); 0.134 on delivered output | Supported |
| H2 within 1.25 x CAISO | 3.29% vs 4.43% and 6.13% vs 7.32% | Supported |
| H3 forest beats straight line | 3.29% vs 4.68% (potential); 6.13% vs 6.46% delivered | Supported |
| H4 cloudy days harder | 6.56% vs 2.24% (potential); 8.00% vs 5.46% delivered | Supported |
| H5 worst over-forecast smaller | 2,221 vs 3,689 MW P95 overshoot, -39.8% (potential); delivered 5,584 vs 4,638 MW, +20.4%, worse than same as 2 days ago | Supported |

- Dollar size against same as 2 days ago: 6.30 points, about $260 million (potential); 1.13 points, about $47 million (delivered). The $260 million is inflated: same as 2 days ago repeats delivered output, so it cannot see solar that was turned down, and on the potential basis every turned-down MW counts as its miss. That makes it an easy bar to beat. A size, not a savings promise; no dollar figure against CAISO.
- Decks: [6-minute deck](deck/capstone3/Capstone3_Deck_6min_round2.pptx) and [backup slides](deck/capstone3/Capstone3_Backup_round2.pptx); notebook: [notebooks/Capstone3_Models_and_Results.ipynb](notebooks/Capstone3_Models_and_Results.ipynb).

## Results on the locked test set, Round 1 (superseded, kept as history)

Round 1 (superseded, kept as history). The current results are in "Results on the locked test set, round 2" above and in the "Round 2: final model v2" section of [deck/capstone3/CAPSTONE3_NUMBERS.md](deck/capstone3/CAPSTONE3_NUMBERS.md).

The model, its settings and 5 hypotheses with pass rules were frozen and committed first (`reports/final_model_spec.md`, `reports/hypotheses.md`, commit `c242a1c`), then the test set was scored once (FAQ Decision D31). Test period: Pacific dates 2026-04-10 to 2026-10-17, 2,457 daylight hours on 187 days (D27 common hours, the 129-hour weather gap left out). It has no winter. Error is divided by EIA 860M monthly nameplate, all CISO. On these hours the nMAE targets are 7.32% (1.25 times CAISO as published, the headline) and 4.43% (1.25 times CAISO adjusted, partly circular because CAISO measures curtailment against its own forecast).

| Forecast | nMAE | Skill vs persistence D-2 | P95 overshoot (vs D-2) | P95 undershoot (vs D-2) | MAPE | Bias |
|---|---|---|---|---|---|---|
| **Gradient-boosted trees (our model)** | **4.43%** | **0.402** | **3,557 MW (-23.3%)** | **1,561 MW (-66.7%)** | **10.2%** | **+494 MW** |
| Ridge (dropped in validation) | 5.21% | 0.342 | 3,701 MW (-20.2%) | 1,872 MW (-60.1%) | 15.0% | +453 MW |
| Climatology (floor) | 6.17% | 0.200 | 4,652 MW (+0.3%) | 2,095 MW (-55.3%) | 15.4% | +422 MW |
| Persistence D-2 (reference) | 7.27% | 0.000 | 4,638 MW | 4,690 MW | 16.9% | +36 MW |
| Persistence D-1 (comparison only, breaks the 10 a.m. rule) | 5.51% | 0.214 | 3,684 MW (-20.6%) | 3,769 MW (-19.6%) | 13.0% | +19 MW |
| CAISO as published (reference) | 5.85% | 0.143 | 5,664 MW (+22.1%) | 1,261 MW (-73.1%) | 13.3% | +1,024 MW |
| CAISO adjusted for curtailment (reference, partly circular) | 3.54% | 0.548 | 1,955 MW (-57.8%) | 2,024 MW (-56.9%) | 7.8% | -322 MW |

| Hypothesis | Test result | Verdict |
|---|---|---|
| H1 Weather adds value: skill vs persistence D-2 at least 0.30 | 0.40 | Supported |
| H2 Close to the pros: nMAE at most 1.25 x CAISO as published (primary) and 1.25 x CAISO adjusted (secondary) | 4.43% vs 7.32% (met); 4.4348% vs 4.4294% (missed by 0.005 points) | Partly supported |
| H3 Trees beat the straight-line model | 4.43% vs 5.21% | Supported |
| H4 Clouds are where the error lives: 60 to 100% cloud worse than 0 to 10% | 5.90% vs 3.80% | Supported |
| H5 It shrinks the reserve: P95 overshoot at least 20% below persistence D-2 | -23.3% | Supported |

- Our error rose from 4.02% in validation to 4.43% on test, mostly in April and May 2026, when far more solar was curtailed than a year earlier. The model forecast too high on average in the test half-year (+494 MW).
- Backup to cover 95 of 100 daylight hours, for today's fleet (EIA 860M nameplate 2026-09, all CISO, 26,034.5 MW): about 3,630 MW with our forecast, 4,790 MW with persistence D-2 and 5,890 MW with CAISO as published (`reports/reserve_test.csv`).
- Charts: `deck/capstone3/figures/`; every deck number with its source: `deck/capstone3/CAPSTONE3_NUMBERS.md` (sections headed "Round 1").

## Repo layout

```
data/raw/         Raw source files, exactly as pulled (committed). PULL_LOG.md documents every pull.
data/processed/   Cleaned, merged tables (not committed)
notebooks/        Exploration and model experiments
src/              Reusable code: data pulls (src/data_pull/), features, models, scoring
reports/figures/  Charts for the deck and final report
docs/             Task 1 memo, Task 2 data source list, data pull brief, data FAQ, data dictionary, data how-to (the project plan lives in the team's Google Sheet)
deck/             Capstone presentation decks (HTML versions; the slides sent to the professor are PowerPoint or Google Slides)
```

## Setup

```bash
git clone <this repo's URL>
cd caiso-solar-forecast
python3 -m venv .venv
source .venv/bin/activate        # Windows: .venv\Scripts\activate
pip install -r requirements.txt
cp .env.example .env             # then paste your own API keys into .env
```

Only whoever re-runs the data pulls needs the free EIA API key (`python -m src.data_pull.run_all --start 2024-01-01 --end 2026-10-17`). Never commit `.env`. Teammates who only analyze the files in `data/raw/` can skip the `.env` step.

## Team workflow

1. Pull before you start: `git pull`.
2. Work on a branch for anything bigger than a typo: `git checkout -b your-name/short-topic`.
3. Commit small and often with a clear message.
4. Open a pull request and have one teammate look at it before merging into `main`.
5. Do not commit processed data, API keys, or large binaries. The raw files in `data/raw/` are the exception.

## Presentation rules

- Send slides to the professor as PowerPoint or Google Slides, never PDF.
- Slide numbers sit at the bottom right of every slide.
- Explain the business problem and the target variable before anything else.

## Milestones

| Date | Milestone |
|---|---|
| Oct 19 | Capstone 1: Issue Selection and Plan (complete) |
| Nov 16 | Capstone 2: Data Understanding and Preparation |
| Dec 14 | Capstone 3: Models and Results |

## Known limits

Details and counts for each item are in `data/raw/PULL_LOG.md`.

- **Short history.** Weather forecasts start on 2024-03-08, so the modeling window is 954 days. January and February appear twice, and other months two or three times.
- **No winter in the test period.** Winter accuracy is checked only in validation.
- **EIA timestamps.** Until 2025-12-02, EIA label L holds the hour that CAISO reports as ending at L minus 1 hour; from about 22:00 UTC that day, label L is the hour ending at L, as EIA documents. CAISO OASIS and Open-Meteo times match the sun. Team rule (FAQ Decision D14): for labels before 2025-12-02 22:00 UTC the hour ending is L minus 1 hour, from that label on it is L, and the hour ending 2025-12-02 21:00 UTC stays missing. With this rule EIA correlates 0.998 with CAISO actual solar on both sides of the change (checked 2026-11-07, `src/checks/eia_timing_check.py`). Why EIA changed is not known. Raw files are never shifted. All raw timestamps are UTC and are converted to Pacific time in processing.
- **Missing data, none filled.** EIA is missing one Pacific day (2024-11-02, 24 hours). CAISO's day-ahead forecast has no data for three days (2024-03-09, 2025-03-08, 2026-03-07). Open-Meteo has a 129-hour gap (2026-04-17 15:00 to 2026-04-22 23:00 UTC) in two columns, `cloud_cover_previous_day2` and `relative_humidity_2m_previous_day1`, inside the test period. The curtailment workbook has no rows for 2025-06-16, and the daily report page for 2025-11-05 does not exist. EIA 860M has no file for 2026-10 yet.
- **Night values.** EIA solar output is slightly negative at night, and some hours at deep night show more than 100 MW (after the timing rule, 351 hours on 65 UTC dates inside the modeling window, still mostly March to July 2024; an earlier count of 373 included 22 hours before the window). Both stay in the raw file. In processing, negative values are set to 0 with the original kept in its own column (FAQ Decision D15), and the deep-night hours are flagged and dropped from training (FAQ Decision D16).
- **Capacity and peak figures disagree across sources.** EIA 860M, CAISO's published statistics, the EIA hourly peak and the OASIS ACTUAL peak differ by several thousand MW in August 2026, and the reasons are not verified. Always name the source and scope next to a capacity or peak figure.
- **Curtailment.** EIA generation is measured after curtailment, so on curtailed days the recorded output is lower than what the sun could have produced. CAISO defines curtailment as the shortfall of actual production against its own forecast, so the series may include forecast error (our reading of the definition). We flag those days.
- **Bid-close timing.** Weather forecasts must be published before the bid close. A forecast issued later would make results look better than they could be in practice.
