# Global robustness check for model version 0.5

Run with `python model/robustness_v05.py`; results in `results/v05/robustness/`. 1,000 draws; in each, every parameter with a range in the input files is drawn at the same time, uniformly between its min and max. The ranges are placeholders, so this tests whether the conclusions depend on the particular numbers we guessed, not whether the numbers are right.

| Conclusion | Holds in | Verdict | When it fails |
|---|---|---|---|
| The tolerated deterioration is higher with low than with high fallback capacity | 99.9 % | **Robust** (also follows analytically) | — |
| More harm per wrong output lowers the tolerated deterioration | 99.6 % | **Robust** (also follows analytically) | — |
| Keeping and checking does less damage with intact than with eroded skills | 100 % | **Robust** | — |
| With intact skills, switching off does less damage than keeping the faulty system | 97 % | **Robust** | harm per error, error growth and error rate all low |
| Silent failure: the two dependencies amplify each other (switching off) | 99 % | **Robust** | short repairs, slow switching even with many providers |
| Silent failure: the two dependencies amplify each other (best response) | 99 % | **Robust** | same |
| Cut-off: a week's warning saves a larger share with intact skills | 100 % (of 877 draws with damage) | **Robust** | — |
| A later detection raises the damage | 100 % | **Robust** | — |
| A day's detection delay costs more once wrong output does harm | 100 % | **Robust** (also follows analytically) | — |
| With eroded skills, switching off does more damage than keeping the faulty system, constant errors | 56 % | **Depends on values** | high harm per error, high error rate, higher fallback capacity |
| Same, with errors that may grow | 17 % | **Depends on values** | fast-growing errors, high harm per error, high error rate |

**Reading:** the conclusions about *directions* (what raises or lowers the threshold, what skills do, how the dependencies combine) hold across the whole parameter space. The conclusion about a *level* (whether, with eroded skills, switching off is actually more expensive than carrying on) depends on how harmful wrong output is and how fast errors grow, so it cannot be stated in general. The shares for that conclusion are not probabilities: they reflect the placeholder ranges (harm per error 0–5, error growth 0–20 % a day).
