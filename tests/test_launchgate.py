import numpy as np
import pandas as pd
import pytest

from launchgate.gate import LOOKS, bar, check, read, read_at, relative, split_p
from launchgate.simulate import KINDS, make_test, run, summarise, usual


def flat(days=28, n=(2000, 2000), x=(200, 200), bad=(100, 100)):
    return pd.DataFrame(
        {"day": range(1, days + 1), "users_a": n[0], "users_b": n[1], "conversions_a": x[0], "conversions_b": x[1], "bad_a": bad[0], "bad_b": bad[1]}
    )


def test_early_looks_need_more_proof():
    bars = [bar(k) for k in range(1, 5)]
    assert bars == sorted(bars, reverse=True)
    assert bars[0] == pytest.approx(4.048) and bars[-1] == pytest.approx(2.024)


def test_four_looks_together_keep_false_alarms_near_five_percent():
    z = np.random.default_rng(1).normal(size=(200_000, 4)).cumsum(axis=1) / np.sqrt(np.arange(1, 5))
    assert (np.abs(z) > [bar(k) for k in range(1, 5)]).any(axis=1).mean() == pytest.approx(0.05, abs=0.003)


def test_relative_lift_and_error_match_simulation():
    rng = np.random.default_rng(2)
    lifts = (rng.binomial(20_000, 0.11, 20_000) / 20_000) / (rng.binomial(20_000, 0.10, 20_000) / 20_000) - 1
    lift, se = relative(2000, 20_000, 2200, 20_000)
    assert lift == pytest.approx(0.10) and se == pytest.approx(lifts.std(), rel=0.03)


def test_clear_win_ships():
    assert read(flat(x=(200, 260)))[-1].verdict == "Ship"


def test_clear_loss_stops_early():
    last = read(flat(x=(200, 140)))[-1]
    assert (last.verdict, last.day) == ("Stop", 7)


def test_no_difference_runs_the_full_test_then_does_not_ship():
    reads = read(flat())
    assert [r.day for r in reads] == list(LOOKS) and reads[-1].verdict == "Don't ship"


def test_broken_split_beats_a_great_lift():
    assert read(flat(n=(2000, 1800), x=(200, 260)))[-1].verdict == "Fix the test"
    assert split_p(1000, 1000) == pytest.approx(1)


def test_win_that_hurts_the_guardrail_does_not_ship():
    last = read(flat(x=(200, 260), bad=(100, 140)))[-1]
    assert last.verdict == "Don't ship" and "guardrail" in last.why


def test_fading_lift_is_not_shipped():
    df = flat()
    df["conversions_b"] = [280] * 7 + [240] * 7 + [205] * 14
    assert "fading" in read_at(df, 28).why and read_at(df, 28).verdict == "Don't ship"


def test_too_few_events_waits():
    assert read_at(flat(n=(20, 20), x=(0, 1), bad=(0, 0)), 7).verdict == "Keep running"


@pytest.mark.parametrize(
    "break_it, message",
    [
        (lambda d: d.drop(columns="bad_a"), "bad_a"),
        (lambda d: d[d["day"] != 3], "no gaps"),
        (lambda d: d.head(5), "at least 7"),
        (lambda d: d.assign(conversions_a=9999), "never above"),
    ],
)
def test_bad_data_gets_a_plain_message(break_it, message):
    with pytest.raises(ValueError, match=message):
        check(break_it(flat()))


def test_simulated_tests_are_repeatable_and_labelled():
    a, b = make_test(5), make_test(5)
    assert a[0].equals(b[0]) and sum(KINDS.values()) == pytest.approx(1)
    assert make_test(1, "Fades away")[2] == 0 and make_test(1, "Real win")[2] > 0


def test_daily_checking_stops_at_the_first_green_day():
    ship, day, claimed = usual(flat(x=(200, 260)), list(range(2, 29)))
    assert ship and day == 2 and claimed == pytest.approx(0.3)


def test_launchgate_makes_fewer_bad_launches():
    t = summarise(run(range(400)))
    assert t.loc["LaunchGate", "bad_share_of_ships"] < t.loc["Check daily, ship when green", "bad_share_of_ships"] / 1.5
    assert t.loc["LaunchGate", "Broken split"] < 0.1
