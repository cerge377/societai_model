# Global robustness check for model version 0.7: stop rules set in advance

Run with `python model/analyses_v07.py`; results in `results/v07/robustness/`. 1,000 draws; all parameters with a range are drawn together, including the bias and observation parameters; the harm estimate at planning time is drawn log-uniformly between a quarter and four times the true harm. Each way of deciding is compared with the best switch-off day in hindsight. Rules and case-by-case decisions act on the wrong output actually noticed.

| Conclusion | Holds in | Verdict | When it fails |
|---|---|---|---|
| Eroded skills: a correctly set rule does at least as well as case-by-case decisions | 99 % | **Robust** | short repairs, much wrong output noticed even without skills |
| Intact skills: same | 86 % | **Mostly robust** | low harm (the rule then stops slightly too early) |
| Eroded skills: a rule calibrated to what can be observed does at least as well as case by case | 95 % | **Robust** | slowly growing errors, short repairs |
| A rule helps more with eroded than with intact skills (where it helps at all) | 90 % | **Robust** | low harm, slow errors, short repairs |
| Eroded skills: a rule set with a wrong harm estimate (× 0.25 to × 4) still does at least as well as case by case | 98 % | **Robust** | harm overestimated, slowly growing errors |
| Eroded skills with a calibrated rule still do more damage than intact skills deciding case by case | 99 % | **Robust: a rule does not replace skills** | — |
| Same as the calibrated-rule result, with noticing independent of skills | 94 % | **Robust** | — |
| Low true harm (< 1): a too-strict rule (harm × 4) does more damage than case by case | 14 % (of 215 draws) | **Rarely**: too-strict rules seldom cost more than case-by-case decisions | — |

Median extra damage over the best decision, across draws (days of normal output): eroded skills: case by case 3.58, rule 0.19, calibrated rule 0.03; intact skills: case by case 0.39, rule 0.05, calibrated rule 0.05.

**Reading:** a stop rule set in advance fixes the *timing* of the stop, mostly where skills are eroded, and a mis-set rule still beats case-by-case decisions in almost all draws. It does not fix the *cost* of stopping: with eroded skills, switching off stays expensive, so a rule complements skills and does not replace them. At the default values, a rule that counts all wrong output fails without skills, because too little wrong output is noticed; the rule has to be set on what can actually be observed.
