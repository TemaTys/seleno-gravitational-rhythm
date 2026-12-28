# Changelog

All releases of the Seleno-Gravitational Rhythm project. Every release is archived on Zenodo under the concept DOI [10.5281/zenodo.20518660](https://doi.org/10.5281/zenodo.20518660), which always resolves to the latest version.

## [2.0.0] - 2026-12-28

SGR 2, a follow-up study. The twelve-window calendar of SGR 1.1 is carried to new cities and countries and re-estimated with an independent method.

### Added

- 35 new daily series. In total 42 series and 140,414,255 records from the United States, Canada, Great Britain and France, 1979–2025.
- A time-stratified estimator (`src/model.py`): each day is compared with the same weekdays of the same month, and the effect is a percentage of the mean day.
- Separate estimates for each of the sixteen states of the cycle: twelve windows and four gaps.
- Re-estimation of all 218 signals of SGR 1.1 with the new method (`outputs/legacy_218.csv`): 206 keep their direction.
- New results: two sectors of the cycle for assaults (+0.75%, p = 0.0024, 12 of 16 series), the monthly wave, property crime in the windows W2–W4 (+0.46%, p = 0.0042, 16 of 21 series), the scene of the event in New York City 911 data, 139 search queries, 12,566 nights of actigraphy.
- Robustness checks for every main result: equal weights, leave-one-series-out, a conditional Poisson model, 19,999 shifted calendars, geomagnetic indices.
- The daily tables of all series, the lunar calendars for eight time zones, the weather and the geomagnetic indices. The whole analysis now runs offline with `python run_all.py` and ends with an automatic verification.
- The SGR 2 article in English and Russian (`docs/`) and six figures in two languages (`figures/`).
- The register of all sources (`docs/data_sources_EN.md`, `docs/data_sources_RU.md`), the analysis plan (`docs/protocol/`), `README_RU.md`, this changelog and checksums of all files (`SHA256SUMS.txt`).

### Changed

- The repository root now holds SGR 2. `README.md`, `CITATION.cff` and `requirements.txt` describe version 2.0.0.

### Preserved

- The complete SGR 1.1 release (code, data, outputs, figures and the article) is kept unchanged in `v1.1/`. It also remains available under the tag `v1.1.0` and the DOI [10.5281/zenodo.20691966](https://doi.org/10.5281/zenodo.20691966).

## [1.1.0] - 2026-06-14

- The cross-city meta-analysis moved to a two-stage scheme: pooling within a city, then HKSJ aggregation between cities, with the city as the unit of replication.
- The article (Russian and English), `README.md`, `CITATION.cff` and the forest plot were updated accordingly.
- Effect sizes, city contributions, the single-database TIER1 and TIER2 findings and the robustness battery are the same as in 1.0.1.

## [1.0.1] - 2026-06-03

- The concept DOI was added to `CITATION.cff` and to the article PDFs.
- The DOI badge in `README.md` was replaced with a stable one.

## [1.0.0] - 2026-06-03

- First public release: the open Python pipeline, the astronomy engine and the ddF detector, per-city correlation analysis, cross-city random-effects meta-analysis with the HKSJ correction, the single-database robustness pipeline, the article in Russian and English.

[2.0.0]: https://github.com/TemaTys/seleno-gravitational-rhythm/releases/tag/v2.0.0
[1.1.0]: https://github.com/TemaTys/seleno-gravitational-rhythm/releases/tag/v1.1.0
[1.0.1]: https://github.com/TemaTys/seleno-gravitational-rhythm/releases/tag/v1.0.1
[1.0.0]: https://github.com/TemaTys/seleno-gravitational-rhythm/releases/tag/v1.0.0
