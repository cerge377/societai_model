# Analytical conditions behind the model's conclusions (v0.5)

The simulation adds timing, buffers and ramp-up, but its main conclusions rest on a few conditions that can be written down without any numbers. These hold for **any** parameter values; the simulation only illustrates them. Notation, all as shares of the AI-dependent work: e = error rate of the faulty AI system, f = what people can do by hand (fallback capacity), s = what can move to another system (switching share), h = harm per wrong unit of work, as a multiple of the value of that work.

## 1. When switching off is cheaper than keeping a faulty system (the stop rule)

On a day when manual work is up to speed and switching works:

- Keeping the system unchecked loses the wrong work and causes harm: cost per unit of AI-dependent work = e × (1 + h).
- Switching it off loses whatever people and other systems cannot cover: cost = 1 − c, with c = min(1, f + s).

Switching off is cheaper if and only if

```latex
e > e^* = \frac{1 - \min(1, f + s)}{1 + h}
```

e* is the **tolerated deterioration**: the error level a dependent institution tolerates before stopping pays.

**What follows, for any values:**
- e* **falls** as fallback capacity f or switching share s rises: the more people and alternatives can cover, the earlier stopping pays.
- e* **falls** as harm per error h rises: the more damage wrong output does, the earlier stopping pays.
- If people and alternatives can cover everything (f + s ≥ 1), e* = 0: switching off pays at any error level.
- With no fallback and no alternative (f = s = 0) and no harm beyond lost output (h = 0), e* = 1: stopping never pays before the system gets everything wrong.
- e* does **not** depend on how fast errors grow. Growth only decides how soon a failing system crosses it (section 2).

The simulated threshold differs from this formula in two ways: buffers absorb part of the lost output (so keeping looks a bit better), and manual work needs a few days to ramp up (so switching off looks a bit worse). Both push the simulated threshold above e*, but neither changes the direction of any of the points above.

## 2. How long a worsening system is kept

If the error rate starts at e₀ and grows by g per day, it reaches the threshold after

```latex
t^* = \frac{\ln(e^*/e_0)}{\ln(1+g)}
```

days (0 if e₀ is already above e*). A lower e* (more skills, more alternatives, more harm per error) shortens t*; a faster-growing error shortens it too.

## 3. Why the two dependencies amplify each other (silent failure, switching off)

Lost output is only discarded once the buffer is full: discarded output = max(0, cumulative gap − buffer). This is convex in the gap. If each dependency alone opens a gap that the buffer can (mostly) absorb, but both together open a gap that overflows it, the combined damage exceeds the sum of the two separate damages. The interaction is therefore positive whenever the buffer is large enough to absorb each single gap but not the combined one, and it grows with the buffer (more slack hides single dependencies, not the combination).

This holds when institutions actually use their outside options. If they keep the faulty system and never switch, provider dependence does not matter and the interaction vanishes by construction.

## 4. Why checking needs skills

Checking a faulty system's output costs staff time (effort c per unit checked), and catches a share q of the errors. Both the capacity to check (f / c units of work) and, by default, the share caught (q = f) rise with fallback capacity. So the benefit of checking rises with f, and is close to zero when f is small. Even if q were independent of f, checking still needs staff time from the same pool, so the conclusion does not depend on q = f.

## 5. Why advance warning needs skills

Warning lets staff start ramping up and switching before a cut-off. It can only bring forward capacity that exists: its value is bounded by f and s, and it stops growing once ramp-up and switching are complete before the cut-off starts. With f = s = 0, warning is worth nothing. (In the model, warning cannot create new skills; for warnings of months rather than days, that assumption would not hold.)

## 6. Detection

Each day of delay adds one more day of unrecognized errors: e × (1 + h) of the AI-dependent work. With harm per error counted, a day of delay costs (1 + h) times what it cost when only lost output counted. Detection therefore matters more the more harm wrong output does, but it remains a smaller lever than reliance on one system (a) and repair time.
