# Assumptions log

Every parameter and simplification in the model, with its current value, source and confidence. This log feeds the data search, the expert interviews and the method chapter of the report.

**Confidence:** low = placeholder or guess · medium = plausible, from a rough source · high = from data

## Parameters

Since version 0.3, all parameter values, ranges, units, sources and confidence levels live in the input files:

- `inputs/inputs_germany.csv`: country-specific values, including the expected levels of skills and providers around 2029 (these define the main scenario)
- `inputs/scenario.csv`: the failure itself and the counterfactual values for intact skills and many providers

This log keeps only the simplifications and open issues.

## Simplifications and open issues

| # | Issue | Effect on results | Possible fix |
|---|---|---|---|
| 1 | **e and a don't match the scenario text.** The text says "a fifth of farms" are skipped, but a × e = 0.7 × 0.2 = 0.14. | Silent-phase losses slightly lower than in the text | Set e ≈ 0.29, or reword the text to "one in seven farms" |
| 2 | **One average farm.** In the scenario, a fifth of farms are skipped completely; the average farm instead loses 14 % a day and never overflows in the silent phase. | Likely underestimates early discards | Split into "skipped" and "collected" farm groups |
| 3 | **Milk age is ignored.** Milk waiting in a full tank for several days would spoil. | Likely underestimates discards, even for short failures | Track milk by age; discard milk older than about 2 days |
| 4 | **(Partly resolved in v0.3: the tank now starts at one day of milk, the average over a collection cycle every second day.)** **The tank starts empty.** Farms collected every second day already need two days of tank space in normal times. | Likely underestimates discards | Add collection frequency per farm type; start with a realistic tank level |
| 5 | **Spare capacity only after the fix.** Before the fix, planning is the bottleneck, not trucks. | Shapes the recovery curve | Check with dairies |
| 6 | **Fallback and switching add up**, capped at 100 %. | Minor | Check whether they compete for the same staff |
| 7 | **Detection delay doesn't depend on skills yet**, although the brief says it should. | Underestimates the value of skills and training | Link t_d to f in a later version |
| 8 | **Switching jumps from 0 to s** on day t_s instead of building up gradually. | Minor | Ramp switching up like fallback |
| 9 | **Regional damage = average farm × 3,800.** | Rough scale only | Several farm types, weighted by number |
| 10 | **Skills change two things at once** in the variants: fallback capacity f and detection day t_d. The depth effect therefore includes faster detection. | Depth effect looks larger than fallback alone would make it | Report fallback and detection separately |
| 11 | **The decomposition is measured from the reference case.** Breadth and depth are what each condition adds on its own to the best case; measured from the main scenario instead, each effect would look much larger. | Size of breadth vs. depth vs. interaction depends on this choice | State the convention in the report; possibly show both |
| 12 | **The interaction is large because fallback and switching substitute for each other.** Either one alone (0.8 + 0.1 or 0.3 + 0.6) covers about 90 % of the AI-dependent work. | Result is sensitive to whether f + s stays below 1 | Sensitivity analysis on f and s |
| 13 | **(Resolved in v0.3.)** The fix day was a fixed calendar day, so a later detection shortened the repair and wrongly reduced the damage. The repair now starts at detection (repair duration T = 10 days). | Detection delay now raises damage, as it should | Update the brief: T is a duration after detection |
| 14 | **The interaction share depends on the buffers.** With an empty starting tank it was 77 % of the price of dependency; with one day of milk at the start it is 48 %. | The size of the interaction is not robust yet | Real data on tank sizes and collection rhythms |
| 15 | **Normal collection is daily in the model**, although many farms are collected every second day. The starting level stands in for this. | Minor for now | Model the collection rhythm if buffers turn out to matter |
| 16 | **The faulty AI system's error rate is constant.** A misaligned system whose behavior gets worse over time would make keeping it running more dangerous, and change the shutdown dilemma. | Keeping the faulty system looks better than it might be | Later version: let the error rate rise over time, or add harm from wrong output (not only lost output) |
