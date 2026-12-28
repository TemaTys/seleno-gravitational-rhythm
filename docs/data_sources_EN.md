# Data sources

SGR 2 uses 42 daily event series from open portals in the United States, Canada, Great Britain and France. The processed daily tables are in data/daily; the file name equals the code in the table. Dates are the first and the last day included; rows with use = 1 form the analysed sample. Together the series contain 140,414,255 records. A record is a police report, a dispatch call or a road crash, so one real-world event can appear in more than one series.

The full Russian register with field-level notes and raw-file checks is in docs/data_sources_RU.md. Every address that was read, with the fields and metadata excerpts, is listed in data/portal_checked.json; download addresses, sizes and checksums of the new sources are in data/external_sources.json.

## Seven original databases (SGR 1.1)

| Source and code | Dates | Days | Records | Date field |
|---|---|---:|---:|---|
| [Chicago](https://data.cityofchicago.org/api/views/ijzp-q8t2) · `chicago` | 2001-01-01…2025-12-31 | 8,644 | 6,878,502 | `date` |
| [Los Angeles](https://data.lacity.org/api/views/63jg-8b9z) · `la` | 2010-01-01…2022-12-31 | 4,261 | 2,456,547 | `DATE OCC` |
| [New York, NYPD complaints](https://data.cityofnewyork.us/api/views/qgea-i56i) · `nyc` | 2009-01-01…2022-12-31 | 4,626 | 6,198,373 | `CMPLNT_FR_DT` |
| [Philadelphia](https://opendataphilly.org/datasets/crime-incidents/) · `philly` | 2006-01-01…2025-12-31 | 6,787 | 3,306,895 | `dispatch_date` |
| [San Francisco, historical series](https://data.sf.gov/api/views/tmnf-yvry) · `sf` | 2003-01-01…2017-12-31 | 5,449 | 2,018,323 | `Date` |
| [New York, 911 calls](https://data.cityofnewyork.us/api/views/d6zx-ckhd) · `nyc911` | 2018-01-01…2025-12-31 | 2,435 | 27,283,936 | `INCIDENT_DATE` |
| [New York, EMS dispatch](https://data.cityofnewyork.us/api/views/76xm-jjuj) · `nycems` | 2005-01-01…2025-08-31 | 7,061 | 26,807,460 | `INCIDENT_DATETIME` |

## Additional police series

| Source and code | Dates | Days | Records | Date field |
|---|---|---:|---:|---|
| [Seattle](https://data.seattle.gov/api/views/tazs-3rd5) · `seattle` | 2008-01-01…2025-12-31 | 6,088 | 1,393,459 | `offense_date` |
| [Austin](https://data.austintexas.gov/api/views/fdj4-gpfu) · `austin` | 2003-01-01…2025-12-31 | 7,914 | 2,474,907 | `occ_date` |
| [Buffalo](https://data.buffalony.gov/api/views/d6g9-xbgu) · `buffalo` | 2006-01-01…2025-12-31 | 6,635 | 313,042 | `incident_datetime` |
| [San Francisco, since 2018](https://data.sf.gov/api/views/wg3w-h783) · `sf2018` | 2018-01-01…2025-12-31 | 2,435 | 655,430 | `incident_date` |
| [Baton Rouge](https://data.brla.gov/api/views/fabb-cnnu) · `batonrouge` | 2011-01-01…2020-02-29 | 3,347 | 458,624 | `offense_date` |
| [Montgomery County](https://data.montgomerycountymd.gov/api/views/icn6-v9z3) · `montgomery` | 2017-01-01…2025-12-31 | 2,800 | 385,126 | `start_date` |
| [Cincinnati](https://data.cincinnati-oh.gov/api/views/t9kw-3jfx) · `cincinnati` | 2020-01-01…2025-12-31 | 1,705 | 118,269 | `eventdate` |
| [Prince George's County](https://data.princegeorgescountymd.gov/api/views/wb4e-w4nf) · `princegeorges` | 2017-03-01…2025-12-31 | 2,680 | 115,981 | `date` |
| [Norfolk](https://data.norfolk.gov/api/views/r7bn-2egr) · `norfolk` | 2022-01-01…2025-12-31 | 1,461 | 81,469 | `date_occu` |
| [Colorado Springs](https://policedata.coloradosprings.gov/api/views/bc88-hemr) · `cosprings` | 2016-01-01…2025-12-31 | 3,166 | 424,838 | `occurredfromdate` |
| [Kansas City](https://data.kcmo.org/api/views/kbzx-7ehe) · `kansascity` | 2015-01-01…2025-12-31 | 3,379 | 501,187 | `from_date` |
| [New Orleans](https://data.nola.gov/api/views/s25y-s63t) · `nola_crime` | 2010-01-01…2025-10-31 | 5,206 | 840,718 | `occurred_date_time` |
| [Dallas](https://www.dallasopendata.com/api/views/qv6i-rri7) · `dallas` | 2017-01-01…2025-12-31 | 2,800 | 856,015 | `date1` |
| [Oakland](https://data.oaklandca.gov/api/views/ppgh-7dqv) · `oakland` | 2012-01-01…2025-12-31 | 4,627 | 771,915 | `datetime` |

## Additional dispatch series

| Source and code | Dates | Days | Records | Date field |
|---|---|---:|---:|---|
| [Seattle, Fire](https://data.seattle.gov/api/views/kzjm-xkqj) · `seattle_fire` | 2004-01-01…2025-12-31 | 7,549 | 1,987,879 | `datetime` |
| [Seattle, Police calls](https://data.seattle.gov/api/views/33kz-ixgy) · `seattle_911` | 2010-01-01…2025-12-31 | 5,357 | 6,799,605 | `cad_event_original_time_queued` |
| [San Francisco, Fire/EMS](https://data.sf.gov/api/views/nuek-vuh3) · `sf_fire` | 2001-01-01…2025-12-31 | 8,644 | 3,071,601 | `call_date` |
| [New York, FDNY](https://data.cityofnewyork.us/api/views/8m42-w767) · `fdny` | 2005-01-01…2025-12-31 | 7,183 | 11,000,848 | `incident_datetime` |
| [New Orleans](https://data.nola.gov/api/views/jsyu-nz5r) · `nola_911` | 2014-01-01…2025-12-31 | 3,896 | 2,868,065 | `timecreate` |
| [Cincinnati](https://data.cincinnati-oh.gov/api/views/y8vb-stgi) · `cincy_911` | 2020-01-01…2025-12-31 | 1,705 | 914,398 | `calldatetime` |
| [Montgomery County](https://data.montgomerycountymd.gov/api/views/98cc-bc7d) · `mont_911` | 2017-05-01…2025-12-31 | 2,680 | 1,326,195 | `start_time` |
| [Los Angeles, LAPD calls](https://data.lacity.org/api/views/iy4q-t9vr) · `lapd_911` | 2010-01-01…2025-12-31 | 5,326 | 11,599,749 | `dispatch_date` |

## Additional road-crash series

| Source and code | Dates | Days | Records | Date field |
|---|---|---:|---:|---|
| [New York](https://data.cityofnewyork.us/api/views/h9gi-nx95) · `nyc_crash` | 2013-01-01…2025-12-31 | 4,261 | 1,994,780 | `crash_date` |
| [Chicago](https://data.cityofchicago.org/api/views/85ca-t3if) · `chicago_crash` | 2018-01-01…2025-12-31 | 2,435 | 752,225 | `crash_date` |
| [Cincinnati](https://data.cincinnati-oh.gov/api/views/7iz8-ecuw) · `cincy_crash` | 2012-12-01…2025-12-31 | 4,292 | 191,532 | `eventdate` |
| [Austin](https://data.austintexas.gov/api/views/y2wy-tgr5) · `austin_crash` | 2010-01-01…2025-12-31 | 5,357 | 210,676 | `crash_timestamp_ct` |
| [Montgomery County](https://data.montgomerycountymd.gov/api/views/bhju-22kf) · `mont_crash` | 2015-01-01…2025-12-31 | 3,531 | 108,196 | `crash_date_time` |
| [Baton Rouge](https://data.brla.gov/api/views/2tu5-7kif) · `br_crash` | 2010-02-01…2020-02-29 | 3,620 | 164,738 | `crash_date` |
| [Los Angeles](https://data.lacity.org/api/views/d5tf-ez2w) · `la_crash` | 2010-01-01…2024-12-31 | 4,992 | 575,827 | `date_occ` |

## New sources added in SGR 2

| Source and code | Dates | Days | Records | Date field |
|---|---|---:|---:|---|
| [Toronto, Major Crime Indicators](https://services.arcgis.com/S9th0jAJ7bqgIRjw/arcgis/rest/services/Major_Crime_Indicators_Open_Data/FeatureServer/0) · `toronto` | 2014-01-01…2025-12-31 | 3,896 | 419,464 | `OCC_YEAR + OCC_DOY` |
| [Boston, BPD](https://data.boston.gov/dataset/6220d948-eae2-4e4b-8723-2dc8e67722a3/resource/b973d8cb-eeb2-4e7e-99da-c92938efc9c0) · `boston` | 2016-01-01…2025-12-31 | 3,135 | 743,424 | `OCCURRED_ON_DATE` |
| [San Diego, NIBRS](https://data.sandiego.gov/datasets/police-nibrs/) · `sandiego` | 2021-07-01…2025-12-31 | 1,645 | 363,477 | `occured_on` |
| [San Diego, Fire/EMS](https://data.sandiego.gov/datasets/fire-ems-incidents/) · `sd_fire` | 2021-07-01…2025-11-30 | 1,490 | 751,946 | `date_response` |
| [France, BAAC](https://www.data.gouv.fr/datasets/bases-de-donnees-annuelles-des-accidents-corporels-de-la-circulation-routiere-annees-de-2005-a-2025) · `france` | 2005-01-01…2025-12-31 | 7,183 | 1,229,910 | `an + mois + jour` |
| [Great Britain, STATS19](https://www.gov.uk/government/statistical-data-sets/road-safety-open-data) · `britain` | 1979-01-01…2025-12-31 | 16,680 | 8,998,704 | `date` |

## Additional measurements

- **Sleep:** de-identified [nightly actigraphy records](https://zenodo.org/records/24071936) of Rodríguez Ferrante et al., release v2.0-PNAS, CC BY 4.0 ([paper](https://pubmed.ncbi.nlm.nih.gov/43117814/)). Only group-level estimates are published here.
- **Search interest:** 139 Google Trends queries for New York State (US-NY), 2015–2026, plus eight control queries for New York State and the United States. Google describes [sampling and normalisation](https://support.google.com/trends/answer/4365533?hl=en-AU).
- **Ridership:** [MTA daily ridership estimates](https://data.ny.gov/api/views/sayj-mze2/) for subway and buses since March 2020, used as a scale check for transit scenes.
- **Weather:** daily temperature, precipitation and snow from [Open-Meteo](https://open-meteo.com/en/docs/historical-weather-api).
- **Geomagnetic background:** daily Ap and mean Kp from [GFZ Potsdam](https://kp.gfz.de/en/data).
- **Astronomy:** lunar phases and the tidal series are computed with [Skyfield](https://rhodesmill.org/skyfield/) and the JPL DE421 ephemeris; the ready calendars are in data/calendar.
