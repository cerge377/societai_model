# Robustness checks for model version 0.4

Run with `python model/robustness_v04.py`; results in `results/v04/robustness/`. All values are placeholders, so these checks test whether the *mechanisms* hold, not whether the numbers are right.

| Message | Verdict | Evidence |
|---|---|---|
| With eroded skills, switching off a faulty AI system does more damage than keeping it | **Holds** | Switching off costs more in 45 of 46 screening runs (at least twice as much in all 45); it only loses when errors grow by 20 % a day, the top of the tested range |
| Checking a faulty system only helps with enough skilled staff | **Holds** | True under every check-quality assumption (q = f, f/2, 2f, or fixed at 0.5), because checking needs staff time; the skill level at which damage disappears moves between about 0.35 and 0.7 |
| The "best mix" is too optimistic to rely on | **Does not change the message** | A simple rule (keep it all, check what staff can) does worse than the best mix but keeps the same order: switching off ≫ keeping > simple rule > best mix |
| Silent failure: the two dependencies amplify each other | **Holds, if institutions use their outside options** | With switching off, the combination's share is positive in all 46 runs (26–80 %). If institutions keep the faulty system and never switch, providers do not matter and the interaction disappears by construction; with the best mix, all damage comes from the combination |
| Cut-off: eroded skills dominate and the combination matters little | **Does not hold in general** | Depends on how many alternatives survive the cut-off: none left → only skills matter (100 %); all left → the combination returns (about 50–60 %) |
| Advance warning is worth much more with intact skills | **Holds** | In every run: a week's notice saves 3–17 % of the damage with eroded skills, 21–100 % with intact skills |
