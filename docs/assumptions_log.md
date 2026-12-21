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
| 16 | **(Resolved in v0.4 and v0.5: the error rate can grow per day; harm from wrong output is counted.)** **The faulty AI system's error rate is constant.** A misaligned system whose behavior gets worse over time would make keeping it running more dangerous, and change the shutdown dilemma. | Keeping the faulty system looks better than it might be | Later version: let the error rate rise over time, or add harm from wrong output (not only lost output) |
| 17 | **Check quality equals fallback capacity (q = f).** The same people check AI output and do the work by hand, so skills count twice. Checking may in reality be easier or harder than doing. | Builds in that skills matter twice | Test q as a separate parameter |
| 18 | **The "best mix" response is an upper bound.** The model picks the best combination of keeping, checking and manual work each day; real institutions under stress will likely do worse. Errors caught by checks are assumed to be corrected at no extra cost. | Damage under "best" is optimistic | Add a simple rule-based response for comparison |
| 19 | **A cut-off hits switching options by a fixed factor** (cutoff_switch_factor = 0.5) and lets staff start ramping up during the advance warning. | Shapes the cut-off results | Expert input on how many alternatives an export control or pause would leave |
| 20 | **The interaction depends on the response.** It appears when institutions turn to their outside options (switching off, or the best mix); if they keep the faulty system and never switch, providers do not matter. | Essay claim 1 holds for institutions that respond by using their outside options | State the condition when reporting the interaction |
| 21 | **In a cut-off, the split depends on how many alternatives survive** (cutoff_switch_factor). A cut-off of all providers leaves only skills; a single provider's withdrawal brings the combination back. | The cut-off split is not robust | Report cut-off results for several shares of surviving alternatives |
| 22 | **Harm from wrong output is one parameter** (harm per error, h: a multiple of the value of the affected work; default 1, range 0–5). In the dairy-only model it stands for spoiled loads, broken cold chains and wasted truck runs; wrong feed orders and animal welfare come with the feed supplier. | Shapes the level of the threshold, not its direction | Expert input per sector; split by type once the feed supplier is in |
| 23 | **Irreversibility is folded into harm per error.** In a model where damage adds up linearly, a separate irreversibility parameter would act exactly like a higher harm per error. High values of h stand for irreversible harm. Real irreversibility (harm that continues after the repair, e.g. weakened animals) needs the animals in the model. | None now | Add with the feed supplier |
| 24 | **"Keep and check" assumes caught errors are corrected at no extra cost**, and the best mix is chosen every day. Its threshold against switching off is therefore optimistic. | Overstates how long checking beats switching off | Rule-based response for comparison (exists as "rule") |
| 25 | **The global robustness check draws all parameters uniformly within placeholder ranges.** Shares of draws are not probabilities; they show which conclusions depend on the guessed numbers. | — | Expert ranges for the AI-side parameters |
| 26 | **The stop rule is myopic.** Institutions compare today's perceived cost of carrying on with the (weighted) cost of switching off at full manual capacity; they do not plan ahead. The benchmark is the best switch-off day in hindsight. | Real stop rules may be better or worse | Compare with other rules (fixed error thresholds set in advance) |
| 27 | **(Resolved in v0.7: only a share of the wrong output is noticed, more with skills.)** **After detection, the error rate is observed correctly**; only the harm per wrong output is misjudged. | Underestimates misjudgment | Add a perceived error rate |
| 28 | **Harm perception rises with skills** (seen share = base + (1 − base) × fallback capacity). A comparison run with perception independent of skills gives similar results, so the main conclusion does not rest on this link. | — | Literature on expertise and error detection |
| 29 | **Once switched off, the system stays off until the repair.** | Simplification | — |
| 30 | **A stop rule set in advance removes the status-quo bias and the deliberation lag**, leaving only an implementation lag (0–1 days). Its trigger is the one-day threshold from v0.5 with the planning-time harm estimate. | A rule that is not followed would do worse | Compliance as a parameter |
| 31 | **The noticed share of wrong output rises with skills** (base + (1 − base) × fallback capacity); a comparison run uses a fixed share. A calibrated rule lowers its trigger by the share the institution expects to notice, and that expectation is assumed correct. | Calibrated rule looks better than with a wrong expectation | Test a mis-estimated noticed share |
| 32 | **Rules use one fixed trigger** (share of wrong output). Real stop criteria could combine several signals (complaints, error counts, harm reports). | — | — |
