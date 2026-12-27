"""Reads an A/B test day by day and says ship, stop, keep running or fix the test."""

from __future__ import annotations

from dataclasses import dataclass

import numpy as np
import pandas as pd
from scipy import stats

COLUMNS = ["day", "users_a", "users_b", "conversions_a", "conversions_b", "bad_a", "bad_b"]
LOOKS = (7, 14, 21, 28)  # whole weeks, so weekday habits cancel out
OBF = {1: 1.960, 2: 1.977, 3: 2.004, 4: 2.024, 5: 2.040}  # O'Brien-Fleming constants, 5% two-sided (Jennison & Turnbull)
SPLIT_ALARM = 0.001  # p-value below this means the 50/50 split is broken
MAX_HARM = 0.10  # the guardrail may be at most this much worse, with 95% confidence


@dataclass
class Read:
    day: int
    verdict: str
    why: str
    lift: float
    low: float
    high: float


def bar(look: int, looks: int = len(LOOKS)) -> float:
    """How many standard errors a result needs at this look. Strict early, close to the usual 1.96 at the end."""
    return OBF[looks] * np.sqrt(looks / look)


def relative(x_a, n_a, x_b, n_b):
    """Relative change of B against A and its standard error."""
    p_a, p_b = x_a / n_a, x_b / n_b
    lift = p_b / p_a - 1
    return lift, (1 + lift) * np.sqrt((1 - p_a) / x_a + (1 - p_b) / x_b)


def split_p(n_a, n_b):
    """Chance of a split this uneven if users were really divided 50/50."""
    return 2 * stats.norm.sf(np.abs(n_a - n_b) / np.sqrt(n_a + n_b))


def check(df: pd.DataFrame) -> None:
    if missing := [c for c in COLUMNS if c not in df]:
        raise ValueError(f"Missing columns: {', '.join(missing)}")
    if list(df["day"]) != list(range(1, len(df) + 1)):
        raise ValueError("Days must run 1, 2, 3... with no gaps.")
    if (df[COLUMNS] < 0).any().any() or any((df[f"{k}_{s}"] > df[f"users_{s}"]).any() for k in ("conversions", "bad") for s in "ab"):
        raise ValueError("Counts must be zero or more, and never above the number of users.")
    if len(df) < LOOKS[0]:
        raise ValueError(f"Needs at least {LOOKS[0]} full days.")


def read_at(df: pd.DataFrame, day: int) -> Read:
    look = LOOKS.index(day) + 1
    t = df[df["day"] <= day].sum()
    if min(t["conversions_a"], t["conversions_b"], t["bad_a"], t["bad_b"]) < 5:
        return Read(day, "Keep running", "Too few events to judge yet.", np.nan, np.nan, np.nan)
    lift, se = relative(t["conversions_a"], t["users_a"], t["conversions_b"], t["users_b"])
    need, last = bar(look), look == len(LOOKS)
    out = lambda verdict, why: Read(day, verdict, why, lift, lift - need * se, lift + need * se)  # noqa: E731
    if split_p(t["users_a"], t["users_b"]) < SPLIT_ALARM:
        return out(
            "Fix the test",
            f"The split is {t['users_a']:,.0f} against {t['users_b']:,.0f} users. That is not a 50/50 test, so the lift can't be trusted.",
        )
    if lift + need * se < 0:
        return out("Stop", "The new version is clearly worse.")
    if lift - need * se <= 0:
        return out(
            "Don't ship" if last else "Keep running", "No clear win after the full test." if last else "Not enough evidence yet for this early look."
        )
    harm, harm_se = relative(t["bad_a"], t["users_a"], t["bad_b"], t["users_b"])
    if harm - 1.645 * harm_se > 0 and harm + 1.645 * harm_se > MAX_HARM:
        return out("Don't ship", f"The win is real, but the guardrail got {harm:.0%} worse.")
    if harm + 1.645 * harm_se > MAX_HARM:
        return out("Don't ship" if last else "Keep running", f"The guardrail could still be more than {MAX_HARM:.0%} worse.")
    if day > 7:
        first, recent = df[df["day"] <= 7].sum(), df[(df["day"] > day - 7) & (df["day"] <= day)].sum()
        l1, s1 = relative(first["conversions_a"], first["users_a"], first["conversions_b"], first["users_b"])
        l2, s2 = relative(recent["conversions_a"], recent["users_a"], recent["conversions_b"], recent["users_b"])
        if (l1 - l2) / np.hypot(s1, s2) > 1.645:
            return out("Don't ship" if last else "Keep running", f"The lift is fading: {l1:+.1%} in week one, {l2:+.1%} in the latest week.")
    return out("Ship", "A clear win, an even split and a safe guardrail.")


def read(df: pd.DataFrame) -> list[Read]:
    """Every weekly look up to the first one that ends the test."""
    check(df)
    reads = []
    for day in (d for d in LOOKS if d <= len(df)):
        reads.append(read_at(df, day))
        if reads[-1].verdict != "Keep running":
            break
    return reads
