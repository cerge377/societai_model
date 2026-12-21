# the socieTAI – Silent failure model

*An independent research project on societal preparedness.*

This repository contains an economic simulation model of a **silent failure of a widely used AI system**: the AI keeps running but produces subtly wrong results, and nobody notices for several days. The model traces how such a failure spreads from the institutions that use the AI to the farms and households that depend on them, using dairy farming in Germany as the use case.

The model is built to answer two questions:

1. **The price of dependency:** how much more damage does a silent failure cause when institutions rely on a few AI providers and have lost the skills to work without AI?
2. **The price of insurance:** which measures, such as monitoring, manual drills, a second system or larger buffers, reduce that damage most per euro?

## Status

**Version 0.7, an early prototype.** Version 0.7 tests stop rules set in advance: switch off once the observed share of wrong output exceeds a trigger agreed before the failure. It compares them with case-by-case decisions and with the best decision in hindsight, tests rules set with a wrong harm estimate, and lets only part of the wrong output be noticed (more with skills). Robustness: `docs/robustness_v07.md`. **Version 0.6.** Version 0.6 lets institutions decide during the failure, with a stop rule based on what they believe: they may misjudge the harm, hesitate to switch off (status-quo bias) and act with a delay. It measures the cost of misjudgment against the best switch-off day in hindsight, with a global robustness check (`docs/robustness_v06.md`). **Version 0.5.** Version 0.5 counts harm from wrong output, not only lost output, and computes the *tolerated deterioration*: the error level at which switching a faulty AI system off becomes cheaper than keeping it. It adds a global robustness check (all parameters varied together) and the analytical conditions behind the main conclusions (`docs/analytical_conditions_v05.md`). **Version 0.4.** Version 0.4 adds three things: a choice of response after detection (switch the faulty AI system off, keep it running, or keep part of it and check it), errors that get worse over time (the misalignment case), and a deliberate cut-off as a second trigger next to the silent failure. It also reports elasticities as a standard output. Version 0.3 reads all parameters from input files (`inputs/`), starts with a realistic tank level, repairs the AI system a fixed time after detection, and adds a first sensitivity analysis (one-at-a-time screening and an f × s grid). Version 0.2 runs the model under the four variants of the scenario brief (few or many providers, eroded or intact skills) and splits the price of dependency into a breadth effect, a depth effect and their interaction. Version 0.1 is kept for reference. Both contain three of the five planned modules, in their simplest form:

| Module | What it does | In v0.1 |
|---|---|---|
| 1. Silent failure and detection | When the AI fails, is noticed and is fixed | Yes |
| 2. Chokepoint institutions | How much of their normal work institutions can still do | The dairy only |
| 3. Dairy farms | Milk, feed and animals on the farm | One average farm, milk only |
| 4. Food availability and households | Shop availability and household stocks | Not yet |
| 5. Damage | Total damage in euros and non-monetary terms | Discarded milk only |

All parameter values are **placeholders**. Results are illustrative, not forecasts.

## How to run it

1. Install Python 3 and the two required libraries:
   ```
   pip install -r requirements.txt
   ```
2. Run the model:
   ```
   python model/analyses_v05.py
   python model/analyses_v06.py
   python model/analyses_v07.py
   ```
3. The script prints a summary and saves a daily table (CSV) and a chart (PNG) next to itself.

To test a different assumption, change the values in `inputs/inputs_germany.csv` (country-specific values) or `inputs/scenario.csv` (the failure and the comparison cases). Both open in Excel (separator: semicolon). A US version only needs an `inputs_us.csv` and one changed line (`COUNTRY_FILE`) in the script.

## Contents

| Folder | Contents |
|---|---|
| `inputs/` | Parameter values with ranges, units, sources and confidence |
| `model/` | The model code; `essay_figures_v4.py` reproduces the essay figures from version 0.3 |
| `results/` | Results of each version: daily tables, charts and sensitivity runs; `results/essay_v4/` holds the figures for the essay (PNG and SVG) |
| `docs/` | Assumptions log: simplifications and open issues |

## Roadmap

1. ~~Run the four variants (few or many providers, eroded or intact skills)~~ done in v0.2
2. Add feed and animal sales on the farm, with the feed supplier as a second institution
3. Add logistics, retail and administration, and the links between them
4. Add households
5. Complete the damage module
6. Add countermeasures, their costs and the probability of a failure
7. Monte Carlo simulation and full sensitivity analysis (a first screening is in v0.3)
8. Replace key placeholders with real data; transfer to the United States
