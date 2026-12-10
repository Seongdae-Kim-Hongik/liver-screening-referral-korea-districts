# Analysis code: referral after liver cancer screening across Korean districts, 2018-2024

This repository contains code, model settings and the model list for a district-level analysis of national liver cancer screening results. It contains no source data, analysis panels, results, figures or manuscript text.

## What the code does
1. `prep/01_build_outcome.py` builds the district-year results from the published tables (KOSIS DT_350007N_001) and checks the totals. `prep/02_panel_spec.py` adds expected numbers and district characteristics and writes the model inputs.
2. `kit/` prepares, fits (R-INLA), checks and summarizes the models in `model_lists/models.csv` with the settings in `settings/config.json`.
3. `prep/05a_extract.R` and `prep/05_derived.py` derive the measures of variation, persistence, agreement and funnel limits. `figures/06_figures.py` draws the figures.

## What cannot be done with this repository alone
The analysis cannot be run end to end. The source statistics, district characteristics, code tables, boundary file, spatial graph and analysis panel are not included. Comments were removed and file paths were changed for publication; syntax was checked, but these public copies have not been run. Set `PROJECT_ROOT` to the project folder and `BOUNDARY_SHP` to a district boundary file.

## Timing
The data had been analyzed before with a binomial likelihood. The analysis was therefore not prespecified in the usual sense, although the model list and judgment rules of the present analysis were saved before its models were fitted.

## Use of AI
AI tools, including Claude (Anthropic), were used in conducting this study and preparing the code.

## Software
R 4.6.0 with INLA 25.10.19; Python 3.9.6 with GeoPandas 1.0.1, NumPy, Pillow and Matplotlib 3.9.4. Other INLA versions were not tested and may change WAIC or estimates, so a rerun may not reproduce every digit.

## Korean identifiers
Korean text is kept where it names source columns, districts, files or run messages. Changing identifiers would stop the code from matching the source data.

## Licence
MIT (code only). Source statistics have their own terms of use.

## Archived version

Version 1.0.0 is archived at https://doi.org/10.5281/zenodo.25056231

## Notes

No constant was added to any count. The `figures` folder on the main branch includes later changes to figure layout and the extraction of fitted values from the saved main model; they refit nothing.
