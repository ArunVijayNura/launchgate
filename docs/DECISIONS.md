# Decisions and limits

## Decisions

**Four weekly looks, not one and not daily.** One look is the cleanest, but nobody waits 28 days when a new version is clearly hurting users. Weekly looks keep that exit, and whole weeks cancel out weekday habits.

**O'Brien-Fleming limits.** They are strict in week one (a result must be 4 standard errors from zero, not 2) and close to normal in week four. So a full-length test loses very little.

**The split check comes first.** If the groups are uneven, the lift means nothing, however good it looks.

**The guardrail must be shown to be safe.** "No significant harm" often means "not enough data". Here the possible harm has to be under 10%.

**It says "keep running" when it is unsure.** At day 28 the same doubt becomes "don't ship".

## How it was tested

- 4,000 simulated tests: 40% no effect, 25% real win, 10% real loss, 10% fading lift, 8% broken split, 7% hurt guardrail. Every rule read the same tests.
- A separate check ran 200,000 tests with no effect. The four looks together raised a false alarm 5% of the time, as designed.
- All results: [results.csv](../data/results.csv).

## What this does not prove

- **The 54% depends on my mix of tests.** Checking daily shipped 11% of the tests with no effect. The rest of its mistakes came from the traps I added.
- **The usual rules here have no split or guardrail check.** Many teams do have one. For them the gap is smaller.
- **I set the 10% guardrail limit, the split alarm and the fading test** using common practice, not tuning.
- The lift it reports is still too high: across everything it shipped, 8.2% claimed on average against 5.5% lasting.
- It handles yes-or-no outcomes for new users counted once. Revenue per user and returning users need different maths.
- One guardrail only. With ten, some will look bad by chance.
