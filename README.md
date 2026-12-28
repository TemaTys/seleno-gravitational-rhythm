# Seleno-Gravitational Rhythm 2 (SGR 2)

**Twelve windows of the lunar cycle in 140 million records. A follow-up to SGR 1.1 on 42 open sources from four countries, with a new estimator and a fully reproducible offline pipeline (1979–2025).**

[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](LICENSE)
[![Python 3.10](https://img.shields.io/badge/python-3.10-blue.svg)](https://www.python.org/)
[![Version](https://img.shields.io/badge/version-2.0.0-green.svg)](https://github.com/TemaTys/seleno-gravitational-rhythm/releases)
[![DOI](https://img.shields.io/badge/DOI-10.5281%2Fzenodo.20518660-orange.svg)](https://doi.org/10.5281/zenodo.20518660)
[![ORCID](https://img.shields.io/badge/ORCID-0009--0006--1974--7894-A6CE39?logo=orcid&logoColor=white)](https://orcid.org/0009-0006-1974-7894)

**Article:** [English (PDF)](docs/Seleno_Gravitational_Rhythm_2_EN.pdf) · [Русский (PDF)](docs/Seleno_Gravitational_Rhythm_2_RU.pdf)<br>
**README:** English · [Русский](README_RU.md)<br>
**Website:** [tysiatskii.com](https://tysiatskii.com)<br>
**Previous part:** [SGR 1.1](v1.1/README.md)

---

![The SGR lunar cycle: twelve windows and four gaps](figures/fig1_cycle_en.png)

## What this repository is

SGR 2 is the second part of the Seleno-Gravitational Rhythm study. The first part, [SGR 1.1](v1.1/README.md), introduced the ddF detector of impulsive lunar tidal waves and the system of twelve windows of the lunar cycle, and demonstrated it on more than 106 million records from five US metropolitan areas.

SGR 2 takes the same calendar further:

- **More data.** 42 daily series and **140,414,255 records**: 21 cities and counties in North America and nationwide series for France and Great Britain, 1979–2025.
- **A new, independent estimator.** Each day is compared only with the same weekdays of the same month. The effect is a percentage of an ordinary day and needs no conversion.
- **Full resolution.** Each of the sixteen states of the cycle, twelve windows and the four gaps between them, is estimated separately.
- **New measurements.** The scene of an event (transit, street, indoors), geomagnetic indices, 139 search queries and 12,566 nights of actigraphy.

The repository contains everything needed to reproduce the results: the daily tables of all 42 series, the lunar calendars, the code and all output tables. The whole analysis runs offline with a single command and ends with an automatic verification.

---

## Key results

1. **The findings of SGR 1.1 hold under a new method.** Re-estimated with an independent estimator, 206 of 218 signals (94%) keep their direction; 22 of them are significant with the same sign both on the earlier period and on the full period extended to 2025.
2. **Two sectors of the cycle.** Assaults are **+0.75%** more frequent in the last-quarter sector (W10, W11, W12 and gap D) than in the first-quarter sector (W4, W5, W6 and gap B): 95% CI 0.27 to 1.23, p = 0.0024, same sign in **12 of 16** series, including all three new cities (Toronto, San Diego, Boston). The result holds with equal weights, leave-one-series-out, a Poisson model, 19,999 shifted calendars and geomagnetic indices.
3. **One wave per month.** The monthly wave of assaults peaks on day 25 of the cycle (p = 0.013). Emergency dispatch calls and injury crashes in US cities peak in the same part of the month, on days 20 and 24.
4. **Property crime.** **+0.46%** in the three windows from New Moon to First Quarter (W2, W3, W4): 95% CI 0.15 to 0.77, p = 0.0042, same sign in **16 of 21** series. On the quarter days themselves property crime is lower: −1.56% in five inland cities (p = 0.0021, 5 of 5 series).
5. **The scene matters.** In New York City, on the day of the tidal wave before a quarter, calls about people in acute emotional crisis rise by 15.3% in transit (p = 0.010) and do not change indoors.
6. **Search queries.** Interest in meditation and practices peaks on the days of New Moon (+0.47 SD, p = 0.0002) and Full Moon (+0.35 SD, p = 0.013). The query “panic attack” rises before the quarters (+0.24 SD, p = 0.0023).
7. **Sleep.** Across 12,566 nights of actigraphy the longest sleep falls on the day of Last Quarter (+14 minutes, p = 0.035) and the shortest in the windows around First Quarter.

![City by city: the same direction of shift](figures/fig2_series_en.png)

![The monthly wave crests in the last-quarter sector](figures/fig3_wave_en.png)

The study describes a population rhythm: the shifts refer to a city as a whole, not to an individual. The mechanism is a hypothesis; it is discussed in section 5 of the article, and section 6 lists the scope of the result and the next steps.

---

## SGR 1.1 and SGR 2

| | SGR 1.1 | SGR 2 |
|---|---|---|
| Data | 7 databases, 5 US metropolitan areas, more than 106 million records, 2001–2025 | 42 series, 21 cities and counties plus France and Great Britain, 140.4 million records, 1979–2025 |
| Calendar | ddF detector, twelve windows of the lunar cycle | the same calendar; all sixteen states estimated separately |
| Estimator | detrended residuals, Hedges' *g*, random-effects meta-analysis with HKSJ, TIER classification | time-stratified comparison (year × month × weekday), percentage of the mean day, pooling by volume |
| Main findings | decrease in property crime near the quadrature in all five cities; 14 TIER1 and 17 TIER2 findings; syzygy/quadrature dichotomy | 206 of 218 signals confirmed in direction; two sectors of the cycle; monthly wave; transit, search and sleep signals |
| Where | [`v1.1/`](v1.1/README.md), tag `v1.1.0`, DOI [10.5281/zenodo.20691966](https://doi.org/10.5281/zenodo.20691966) | this release, tag `v2.0.0` |

The complete SGR 1.1 release (code, data, outputs, figures and the article) is kept unchanged in [`v1.1/`](v1.1/README.md). SGR 1.1 counted all rows of the source files. SGR 2 counts the analysed sample: every 911 event is counted once, service categories of the 911 log are left out, and the months from March 2020 to June 2021 are excluded. Counted this way, the seven original databases contribute 75.0 million records.

---

## How to cite

> Tysiatskii, A. (2026). *Seleno-Gravitational Rhythm 2 (SGR 2): Twelve windows of the lunar cycle in 140 million records.* Zenodo. https://doi.org/10.5281/zenodo.20518660

The DOI above is the concept DOI of the project: it always resolves to the latest version. The first part of the study is archived as version 1.1.0: https://doi.org/10.5281/zenodo.20691966.

BibTeX and a machine-readable citation are provided in [`CITATION.cff`](CITATION.cff). The version history is in [`CHANGELOG.md`](CHANGELOG.md).

---

## Repository structure

```
seleno-gravitational-rhythm/
├── README.md, README_RU.md   ← overview in English and Russian
├── CHANGELOG.md              ← version history
├── CITATION.cff              ← machine-readable citation
├── LICENSE                   ← MIT
├── requirements.txt          ← pinned library versions
├── run_all.py                ← single entry point: full analysis and verification
├── SHA256SUMS.txt            ← checksums of all released files
├── src/
│   ├── model.py              ← time-stratified estimator: design, exposure, fit, pooling
│   ├── contour1.py           ← cross-source contrasts and sensitivity analyses
│   ├── contour2.py           ← sixteen-state map of the unique databases
│   ├── countcheck.py         ← conditional Poisson check
│   ├── validation.py         ← shifted calendars, whole-profile comparison, transfer
│   ├── structure.py, followup.py, diagnostics.py, lighting.py   ← additional analyses
│   ├── sleep.py              ← actigraphy analysis
│   ├── google_controls.py    ← additional search queries
│   ├── catalog.py, export.py, figures.py   ← source register, JSON results, figures
│   ├── verify.py, release.py ← automatic checks and checksums
│   └── astro.py, moon.py, caldays.py, download.py, external.py, raw.py, prepare.py, snapshot.py
│                             ← optional rebuild of calendars and daily tables from raw sources
├── data/
│   ├── daily/                ← daily tables of all 42 series and of the search queries
│   ├── calendar/             ← sixteen-state calendars for eight time zones; holidays
│   ├── weather/              ← daily weather of US cities; geomagnetic indices Ap and Kp
│   ├── external_daily/, raw_daily/   ← audit tables of the new and the original sources
│   └── *.json, *.csv         ← registry of series, dictionaries, source metadata
├── outputs/                  ← all output tables (CSV)
├── results/                  ← final JSON files
├── figures/                  ← six figures, English and Russian
├── docs/
│   ├── Seleno_Gravitational_Rhythm_2_EN.pdf   ← article (English)
│   ├── Seleno_Gravitational_Rhythm_2_RU.pdf   ← article (Russian)
│   ├── data_sources_EN.md, data_sources_RU.md ← register of all sources
│   ├── RELEASE_NOTES_v2.0.0.md
│   └── protocol/             ← analysis plan written before the new sources were computed
└── v1.1/                     ← the previous release, SGR 1.1, in full
```

---

## Reproducing the analysis

### 1. Environment

```bash
python --version          # 3.10
pip install -r requirements.txt
```

Pinned versions: NumPy 2.2.4, pandas 2.2.3, SciPy 1.15.2, Matplotlib 3.10.1.

### 2. Full analysis

```bash
python run_all.py
```

The script refits every model from the daily tables in `data/`, rebuilds the output tables, the JSON results and the figures, and then verifies the headline numbers. No internet access is needed. Runtime: a few minutes on an ordinary laptop.

### 3. Verification only

```bash
python run_all.py --verify-only --hashes
```

Checks the SHA-256 checksums of all released files and the results without refitting.

### 4. Optional: individual nights of sleep and raw sources

The repository ships aggregated sleep estimates. To refit them from the individual nights, download the open archive of Rodríguez Ferrante and colleagues ([Zenodo record 24071936](https://zenodo.org/records/24071936)) and run the analysis again:

```bash
pip install requests==2.32.5
python src/download.py sleep
python run_all.py --require-sleep
```

The addresses of all 42 sources, their date fields and volumes are listed in [`docs/data_sources_EN.md`](docs/data_sources_EN.md). The scripts `src/download.py`, `src/external.py`, `src/raw.py` and `src/prepare.py` rebuild the daily tables from the raw files, and `src/astro.py` recomputes the calendars from the JPL DE421 ephemeris.

---

## Key outputs

- `results/study.json` — all headline numbers of the article in one file
- `results/table.json` — 5,024 estimates: every outcome in each of the sixteen states (cities, New York City 911 and EMS, search queries, sleep)
- `results/legacy_218.json`, `outputs/legacy_218.csv` — the 218 signals of SGR 1.1 re-estimated with the new method
- `outputs/contrasts.csv` — cross-source contrasts with all sensitivity variants
- `outputs/confirm.csv` — contrasts of the analysis plan by group of sources
- `outputs/harmonics.csv` — the monthly wave
- `outputs/edp_scenes.csv` — calls by scene of the event
- `outputs/contour2.csv.gz` — the full sixteen-state map of the unique databases
- `outputs/sleep.csv` — sleep in the sixteen states
- `figures/fig1_cycle`, `fig2_series`, `fig3_wave`, `fig4_windows`, `fig5_scenes`, `fig6_search_sleep` — figures of the article (`_en.png`, `_ru.png`)

---

## Method in one paragraph

The calendar is the same as in SGR 1.1: the positions of the Moon and the Sun are computed from the JPL DE421 ephemeris with Skyfield, the ddF detector marks the days of an impulsive tidal wave, and every day receives one of sixteen states: twelve windows (the wave before a phase, the day of the phase and the wave after it, for each of the four phases) and four gaps. The daily count of each series is compared within a stratum “year × month × weekday”, with covariates for the day of the month, holidays and, for US series, the weather. The effect is expressed as a percentage of the mean daily count. Series are pooled with weights proportional to their volume, and uncertainty is computed over calendar quarters shared by all series, so cities that live by one calendar are not treated as independent. Every main result passes the same battery of checks: equal weights, leave-one-series-out, a conditional Poisson model, 19,999 shifted calendars, geomagnetic indices and a fit without the weather. An injected shift of +0.50% is recovered exactly in all 543 combinations of series and contrasts.

---

## License

- **Code:** MIT License (see [`LICENSE`](LICENSE)).
- **Derived data tables and figures:** Creative Commons Attribution 4.0 International (CC BY 4.0).
- **Raw data:** licensed by the respective open-data portals; please consult each portal's terms.

---

## Author

**Artem Tysiatskii** (TemaTys) — Independent researcher and software developer. Website: [tysiatskii.com](https://tysiatskii.com) · ORCID: [0009-0006-1974-7894](https://orcid.org/0009-0006-1974-7894) · Email: artem.tysiatskii@gmail.com

The author thanks the open-data programs of the cities, counties and national agencies listed in the data register, Guadalupe Rodríguez Ferrante and colleagues for the open sleep dataset, the developers of Skyfield and the JPL Solar System Dynamics group for the DE421 ephemeris.

---

## Contact and contributions

Issues, replications on other cities and countries, and methodological discussion are welcome via GitHub Issues. For dataset-specific questions, please consult the source open-data portal first.
