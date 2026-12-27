"""LaunchGate demo.  streamlit run app/app.py"""

import sys
from pathlib import Path

import pandas as pd
import plotly.graph_objects as go
import streamlit as st

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from launchgate.gate import read, relative  # noqa: E402
from launchgate.simulate import KINDS, make_test, usual  # noqa: E402

BLUE, ORANGE, GREY = "#257de0", "#f47230", "#c2c2c2"
st.set_page_config(page_title="LaunchGate", page_icon="🚦", layout="wide")
st.title("🚦 LaunchGate")
st.markdown(
    "**The A/B test is green. Is it safe to ship?** Four checks first: enough proof, a fair split, a lift that lasts, and no harm elsewhere."
)
st.caption("The tests are simulated, so the true answer is known.")
tab_read, tab_score = st.tabs(["Read a test", "How good is it?"])


def tidy(fig: go.Figure, title: str, height: int) -> go.Figure:
    fig.update_layout(
        title=title,
        height=height,
        plot_bgcolor="#ffffff",
        font_color="#191919",
        margin={"l": 10, "r": 20, "t": 50, "b": 10},
        legend={"orientation": "h", "y": -0.2},
    )
    fig.update_xaxes(gridcolor="#e7e7e7", zeroline=False)
    fig.update_yaxes(gridcolor="#e7e7e7", zeroline=False)
    return fig


with tab_read:
    a, b = st.columns(2)
    kind = a.selectbox("What is really going on in the test", list(KINDS), index=list(KINDS).index("Fades away"))
    seed = b.number_input("Test number (random seed)", 1, 9999, 50)
    with st.expander("Use your own data"):
        st.markdown(
            "One row per day: `day, users_a, users_b, conversions_a, conversions_b, bad_a, bad_b`. Count each user once, on the day they joined. "
            "**bad** is the thing you must not hurt, such as refunds or uninstalls. Looks happen on days 7, 14, 21 and 28."
        )
        up = st.file_uploader("Test results (CSV)", type="csv")
    df, _, truth = make_test(int(seed), kind)
    own = False
    if up is not None:
        try:
            mine = pd.read_csv(up)
            read(mine)
            df, own = mine, True
        except Exception as err:  # an uploaded file can be wrong in many ways
            st.error(f"This data can't be used: {err} Showing the example instead.")
    reads = read(df)
    last = reads[-1]
    {"Ship": st.success, "Keep running": st.info}.get(last.verdict, st.warning)(f"**Day {last.day}: {last.verdict}.** {last.why}")
    if not own:
        ship, day, claimed = usual(df, list(range(2, len(df) + 1)))
        st.markdown(
            (
                f"Checking every day would have **shipped on day {day}**, claiming {claimed:+.1%}. "
                if ship
                else "Checking every day would not have shipped it. "
            )
            + f"The true lasting lift is **{truth:+.1%}**."
        )
    c = df.set_index("day").cumsum()
    lift, se = relative(c["conversions_a"], c["users_a"], c["conversions_b"], c["users_b"])
    fig = go.Figure()
    fig.add_scatter(
        x=[*c.index[1:], *c.index[:0:-1]],
        y=[*(lift + 1.96 * se)[1:], *(lift - 1.96 * se)[:0:-1]],
        fill="toself",
        mode="lines",
        line_width=0,
        fillcolor="rgba(194,194,194,0.35)",
        name="Usual 95% range",
        hoverinfo="skip",
    )
    fig.add_scatter(
        x=c.index[1:],
        y=lift[1:],
        mode="lines",
        line={"color": "#666666", "width": 2},
        name="Lift so far",
        hovertemplate="Day %{x}: %{y:.1%}<extra></extra>",
    )
    fig.add_scatter(
        x=[r.day for r in reads],
        y=[r.lift for r in reads],
        mode="markers",
        marker={"size": 11, "color": BLUE},
        name="LaunchGate look and range",
        error_y={"type": "data", "array": [r.high - r.lift for r in reads], "color": BLUE, "thickness": 2},
        text=[r.verdict for r in reads],
        hovertemplate="Day %{x}: %{y:.1%}<br>%{text}<extra></extra>",
    )
    fig.add_hline(y=0, line={"color": "#191919", "width": 1})
    tidy(fig, "Lift of the new version, all days so far", 400)
    fig.update_yaxes(
        tickformat="+.0%",
        range=[
            min(float((lift - 1.96 * se)[3:].min()), min(r.low for r in reads if r.low == r.low) if last.low == last.low else 0) * 1.1 - 0.01,
            max(float((lift + 1.96 * se)[3:].max()), max((r.high for r in reads if r.high == r.high), default=0)) * 1.1,
        ],
    )
    fig.update_xaxes(title="Day of the test")
    st.plotly_chart(fig, width="stretch")
    st.dataframe(
        pd.DataFrame(
            [{"Day": r.day, "Lift": 100 * r.lift, "Low": 100 * r.low, "High": 100 * r.high, "Verdict": r.verdict, "Why": r.why} for r in reads]
        ),
        hide_index=True,
        width="stretch",
        column_config={k: st.column_config.NumberColumn(format="%+.1f%%") for k in ("Lift", "Low", "High")},
    )

with tab_score:
    st.markdown("4,000 simulated tests. A **bad launch** is one with no lasting lift, a loss, a broken split or a hurt guardrail.")
    res = pd.read_csv(ROOT / "data" / "results.csv").set_index("rule")
    fig = go.Figure(
        go.Bar(
            x=res["bad_share_of_ships"],
            y=res.index,
            orientation="h",
            marker_color=[BLUE if r == "LaunchGate" else GREY for r in res.index],
            width=0.6,
            text=[f"{v:.0%}" for v in res["bad_share_of_ships"]],
            textposition="outside",
            cliponaxis=False,
            hovertemplate="%{y}: %{x:.0%}<extra></extra>",
        )
    )
    tidy(fig, "Share of launches that were a mistake", 280)
    fig.update_xaxes(tickformat=".0%", range=[0, 0.7])
    fig.update_yaxes(autorange="reversed", showgrid=False)
    st.plotly_chart(fig, width="stretch")
    pct = ["bad_share_of_ships", "wins_found", "claimed_lift", "true_lift"]
    st.dataframe(
        res[[*pct, "days"]]
        .mul([100, 100, 100, 100, 1])
        .reset_index()
        .set_axis(["Rule", "Bad launches", "Real wins found", "Lift claimed", "Lift that lasts", "Average days"], axis=1),
        hide_index=True,
        width="stretch",
        column_config={
            "Bad launches": st.column_config.NumberColumn(format="%.0f%%"),
            "Real wins found": st.column_config.NumberColumn(format="%.0f%%"),
            "Lift claimed": st.column_config.NumberColumn(format="%.1f%%"),
            "Lift that lasts": st.column_config.NumberColumn(format="%.1f%%"),
            "Average days": st.column_config.NumberColumn(format="%.0f"),
        },
    )
    st.subheader("How often each kind of test gets shipped")
    st.dataframe(
        res[list(KINDS)].mul(100).T.rename_axis("Kind of test").reset_index(),
        hide_index=True,
        width="stretch",
        column_config={r: st.column_config.NumberColumn(format="%.0f%%") for r in res.index},
    )
    st.markdown(
        f"- **Safety has a price.** It finds {res.loc['LaunchGate', 'wins_found']:.0%} of real wins. Waiting all 28 days finds "
        f"{res.loc['Wait 28 days, then look once', 'wins_found']:.0%}.\n"
        f"- **Fading lifts are its weak spot.** It still ships {res.loc['LaunchGate', 'Fades away']:.0%} of them.\n"
        "- **The mix of tests is my assumption.** With more real wins, every rule looks better."
    )
