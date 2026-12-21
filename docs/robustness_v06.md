# Global robustness check for model version 0.6

Run with `python model/analyses_v06.py`; results in `results/v06/robustness/`. 1,000 draws; all parameters with a range are drawn together, including the three bias parameters (harm seen without skills 0–0.5, status-quo bias 1–2, decision lag 0–3 days). Each decision is compared with the best possible switch-off day in hindsight.

| Conclusion | Holds in | Verdict | When it fails |
|---|---|---|---|
| Dangerous output (true harm ≥ 2), eroded skills: the faulty system runs longer than it should | 93 % (of 563 draws) | **Robust** | no decision lag, slow switching even with many providers, slowly growing errors |
| Dangerous output, intact skills: the system is still switched off before the repair | 99.6 % | **Robust** | — |
| Misjudgment costs more with eroded than with intact skills (harm perception tied to skills) | 82 % | **Mostly robust** | slowly growing errors, low harm, short repairs (where misjudgment costs little either way) |
| Same, with harm perception independent of skills | 78 % | **Mostly robust** | same |

Median cost of misjudgment across draws, in days of normal output: eroded 1.33 (independent perception 1.09), intact 0.27 (0.34).

**Reading:** the protective effect of skills on the stop decision does not depend on the assumption that skilled people see harm better. It comes mainly from the margin: with skills, switching off is clearly the better option, so biases rarely change the decision; without skills, the decision sits near the threshold and small biases tip it.
