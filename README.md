# 🚦 LaunchGate

**The A/B test is green. Is it safe to ship?** LaunchGate reads a test once a week and answers ship, stop, keep running, or fix the test, with the reason.

**[▶ Try it live](https://launchgate.streamlit.app/)** · [![CI](https://github.com/ArunVijayNura/launchgate/actions/workflows/ci.yml/badge.svg)](https://github.com/ArunVijayNura/launchgate/actions/workflows/ci.yml)

![Reading a test whose lift fades](docs/img/read.png)

> The tests are simulated, so the true effect of every launch is known. No real product data is used.

## What I found

**Checking a test every day and shipping when it turns green made 54% of launches a mistake.** Waiting longer barely helped, because more data does not fix a broken split, a fading lift or a hurt guardrail.

4,000 simulated tests, 28 days each, 2,000 users a day in each group:

| Rule | Launches that were a mistake | Real wins found | Average days |
|---|--:|--:|--:|
| Check daily, ship when green | **54%** | 88% | 15 |
| Wait 14 days, then look once | 49% | 66% | 14 |
| Wait 28 days, then look once | 46% | 81% | 28 |
| **LaunchGate** | **20%** | 75% | 23 |

*A mistake is a launch with no lasting lift, a loss, a broken split or a hurt guardrail.*

1. **Early wins are oversold.** Daily checking claimed an average lift of 11.1%. What lasted was 4.0%.
2. **The split check matters most for its size.** It is one line of maths. Without it, 55% to 89% of broken tests got shipped. With it, none did.
3. **Safety has a price.** LaunchGate misses 25% of real wins. Waiting all 28 days misses 19%.

## When this does not hold

- **Fading lifts are the weak spot.** It still ships 42% of them. Four weeks is often too short to tell a slow fade from noise.
- **The mix of tests is my assumption:** 25% real wins, 40% no effect, 35% with some trap. With more real wins, every rule looks better.

## The four checks

| Check | Question | How |
|---|---|---|
| **Proof** | Is the win real, given that we look four times? | O'Brien-Fleming limits: very strict in week one, close to normal by week four |
| **Split** | Did each version get half the users? | Alarm when a split this uneven has less than a 1 in 1,000 chance |
| **Lasting** | Is week one doing all the work? | Compares the first week with the latest week |
| **Guardrail** | Did something else get worse? | The harm must be shown to be under 10% |

## Try it

```bash
git clone https://github.com/ArunVijayNura/launchgate && cd launchgate
pip install -e ".[app,dev]"
streamlit run app/app.py
pytest                          # 17 tests
python -m launchgate.simulate   # rebuild the results table
```

With your own test, one row per day:

```python
import pandas as pd
from launchgate.gate import read

# day, users_a, users_b, conversions_a, conversions_b, bad_a, bad_b
for look in read(pd.read_csv("my_test.csv")):
    print(look.day, look.verdict, look.why)
```

## Product docs

- [PRD](docs/PRD.md): users, requirements, metrics, launch plan
- [Decisions and limits](docs/DECISIONS.md): choices, and what this does not prove

Related: [LiftLab](https://github.com/ArunVijayNura/liftlab) (the same question for ads, by city) and [EarlyRead](https://github.com/ArunVijayNura/earlyread) (when a new campaign has shown enough).

MIT licence.
