"""Fake A/B tests with a known true answer, and the usual ways of reading them.   python -m launchgate.simulate"""

from __future__ import annotations

from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np
import pandas as pd

from launchgate.gate import read, relative

DAYS, BASE, BAD = 28, 0.10, 0.05
KINDS = {"No effect": 0.40, "Real win": 0.25, "Real loss": 0.10, "Fades away": 0.10, "Broken split": 0.08, "Hurts the guardrail": 0.07}


def make_test(seed: int, kind: str | None = None, users: int = 2000) -> tuple[pd.DataFrame, str, float]:
    """Returns daily counts, the kind of test, and the true lift once any novelty has worn off."""
    rng = np.random.default_rng(seed)
    kind = kind or rng.choice(list(KINDS), p=list(KINDS.values()))
    size = rng.uniform(0.03, 0.10)
    lasting = {"Real win": size, "Real loss": -size, "Hurts the guardrail": size}.get(kind, 0.0)
    lift = np.full(DAYS, lasting)
    if kind == "Fades away":
        lift = 2.5 * size * np.exp(-np.arange(DAYS) / 6)
    n_a, n_b = rng.poisson(users, DAYS), rng.poisson(users, DAYS)
    week = 1 + 0.10 * np.sin(2 * np.pi * np.arange(DAYS) / 7)
    x_a, x_b = rng.binomial(n_a, BASE * week), rng.binomial(n_b, BASE * week * (1 + lift))
    g_a, g_b = rng.binomial(n_a, BAD), rng.binomial(n_b, BAD * (1.30 if kind == "Hurts the guardrail" else 1))
    if kind == "Broken split":  # some B users leave before they are counted, and none of them had converted
        n_b = n_b - rng.binomial(n_b - x_b - g_b, 0.06)
    df = pd.DataFrame(
        {"day": np.arange(1, DAYS + 1), "users_a": n_a, "users_b": n_b, "conversions_a": x_a, "conversions_b": x_b, "bad_a": g_a, "bad_b": g_b}
    )
    return df, kind, lasting


def usual(df: pd.DataFrame, days: list[int]) -> tuple[bool, int, float]:
    """Ship the first time p < 0.05 on one of these days."""
    c = df.cumsum()
    lift, se = relative(c["conversions_a"], c["users_a"], c["conversions_b"], c["users_b"])
    for d in days:
        if abs(lift[d - 1]) / se[d - 1] > 1.96:
            return bool(lift[d - 1] > 0), d, float(lift[d - 1])
    return False, days[-1], float(lift[days[-1] - 1])


def one(seed: int, kind: str | None = None) -> list[dict]:
    df, kind, truth = make_test(seed, kind)
    last = read(df)[-1]
    calls = {
        "Check daily, ship when green": usual(df, list(range(2, DAYS + 1))),
        "Wait 14 days, then look once": usual(df, [14]),
        "Wait 28 days, then look once": usual(df, [28]),
        "LaunchGate": (last.verdict == "Ship", last.day, last.lift),
    }
    return [{"seed": seed, "kind": kind, "truth": truth, "rule": r, "ship": s, "day": d, "claimed": c} for r, (s, d, c) in calls.items()]


def run(seeds: range, kind: str | None = None) -> pd.DataFrame:
    with ProcessPoolExecutor(4) as pool:
        return pd.DataFrame([r for rows in pool.map(one, seeds, [kind] * len(seeds), chunksize=50) for r in rows])


def summarise(r: pd.DataFrame) -> pd.DataFrame:
    shipped, out = r[r["ship"]], pd.DataFrame(index=r["rule"].unique())
    good = r["kind"] == "Real win"
    out["shipped"] = shipped.groupby("rule").size() / r["seed"].nunique()
    out["bad_share_of_ships"] = 1 - shipped.assign(g=shipped["kind"] == "Real win").groupby("rule")["g"].mean()
    out["wins_found"] = r[good].groupby("rule")["ship"].mean()
    out["claimed_lift"] = shipped.groupby("rule")["claimed"].mean()
    out["true_lift"] = shipped.groupby("rule")["truth"].mean()
    out["days"] = r.groupby("rule")["day"].mean()
    for k in KINDS:
        out[k] = r[r["kind"] == k].groupby("rule")["ship"].mean()
    return out


if __name__ == "__main__":
    table = summarise(run(range(10_000, 14_000)))
    table.round(4).rename_axis("rule").to_csv(Path(__file__).resolve().parents[2] / "data" / "results.csv")
    print(table.round(3).T.to_string())
