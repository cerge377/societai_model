# the socieTAI – Silent failure model

*An independent research project on societal preparedness.*

This repository contains an economic simulation model of a **silent failure of a widely used AI system**: the AI keeps running but produces subtly wrong results, and nobody notices for several days. The model traces how such a failure spreads from the institutions that use the AI to the farms and households that depend on them, using dairy farming in Germany as the use case.

The model is built to answer two questions:

1. **The price of dependency:** how much more damage does a silent failure cause when institutions rely on a few AI providers and have lost the skills to work without AI?
2. **The price of insurance:** which measures, such as monitoring, manual drills, a second system or larger buffers, reduce that damage most per euro?

## Status

**Version 0.1, an early prototype.** It contains three of the five planned modules, in their simplest form:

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
   python model/silent_failure_model_v01.py
   ```
3. The script prints a summary and saves a daily table (CSV) and a chart (PNG) next to itself.

To test a different assumption, change the values in the parameter block at the top of the script.

## Contents

| Folder | Contents |
|---|---|
| `model/` | The model code |
| `results/` | Results of each version: daily table and chart |
| `docs/` | Assumptions log: every parameter and simplification, with its source and confidence |

## Roadmap

1. Run the four variants (few or many providers, eroded or intact skills)
2. Add feed and animal sales on the farm, with the feed supplier as a second institution
3. Add logistics, retail and administration, and the links between them
4. Add households
5. Complete the damage module
6. Add countermeasures, their costs and the probability of a failure
7. Monte Carlo simulation and sensitivity analysis
8. Replace key placeholders with real data; transfer to the United States
