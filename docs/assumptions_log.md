# Assumptions log

Every parameter and simplification in the model, with its current value, source and confidence. This log feeds the data search, the expert interviews and the method chapter of the report.

**Confidence:** low = placeholder or guess · medium = plausible, from a rough source · high = from data

## Parameters (version 0.1, main scenario)

| Symbol | Parameter | Value | Source | Confidence | Data needed |
|---|---|---|---|---|---|
| e | Error rate of the AI system | 0.2 | Scenario brief, ch. 5 | low | Expert input, past software failures |
| t_d | Detection day | 4 | Scenario brief, ch. 4 | low | Expert input, automation bias research |
| T | Fix day | 14 | Scenario brief, ch. 4 | low | Past software failures |
| a | Dairy: share of planning that runs on the AI | 0.7 | Scenario brief, ch. 5 | low | Dairy interviews, AI-use surveys |
| f | Dairy: fallback capacity (eroded skills) | 0.3 | Scenario brief, ch. 5 | low | Dairy interviews, workforce age structure |
| r | Ramp-up time of manual fallback | 3 days | Scenario brief, ch. 5 | low | Dairy interviews |
| s | Switching share (few providers) | 0.1 | Scenario brief, ch. 5 | low | Expert input |
| t_s | Switching time | 7 days | Own placeholder, not in the brief | low | Expert input |
| k | Recovery speed after the fix | 0.3 per day | Own placeholder, chosen so that operations are back to normal around day 20 | low | Literature, past failures |
| – | Spare truck capacity after the fix | 20 % | Own placeholder | low | Dairy interviews |
| – | Farms in the region | 3,800 | Scenario brief, ch. 4 (LKV Baden-Württemberg) | medium | LKV statistics |
| – | Milk per farm and day | 1,500 kg | 5,700 t / 3,800 farms | medium | LKV, Testbetriebsnetz |
| – | Tank capacity | 2 days of milk | Scenario brief, ch. 4 | low | Farm data, by farm type |
| – | Milk price | 0.50 EUR/kg | Placeholder | low | Market statistics |

## Simplifications and open issues

| # | Issue | Effect on results | Possible fix |
|---|---|---|---|
| 1 | **e and a don't match the scenario text.** The text says "a fifth of farms" are skipped, but a × e = 0.7 × 0.2 = 0.14. | Silent-phase losses slightly lower than in the text | Set e ≈ 0.29, or reword the text to "one in seven farms" |
| 2 | **One average farm.** In the scenario, a fifth of farms are skipped completely; the average farm instead loses 14 % a day and never overflows in the silent phase. | Likely underestimates early discards | Split into "skipped" and "collected" farm groups |
| 3 | **Milk age is ignored.** Milk waiting in a full tank for several days would spoil. | Likely underestimates discards, even for short failures | Track milk by age; discard milk older than about 2 days |
| 4 | **The tank starts empty.** Farms collected every second day already need two days of tank space in normal times. | Likely underestimates discards | Add collection frequency per farm type; start with a realistic tank level |
| 5 | **Spare capacity only after the fix.** Before the fix, planning is the bottleneck, not trucks. | Shapes the recovery curve | Check with dairies |
| 6 | **Fallback and switching add up**, capped at 100 %. | Minor | Check whether they compete for the same staff |
| 7 | **Detection delay doesn't depend on skills yet**, although the brief says it should. | Underestimates the value of skills and training | Link t_d to f in a later version |
| 8 | **Switching jumps from 0 to s** on day t_s instead of building up gradually. | Minor | Ramp switching up like fallback |
| 9 | **Regional damage = average farm × 3,800.** | Rough scale only | Several farm types, weighted by number |
