"""Launch with streamlit run dashboard/app.py from the project root."""

import pandas as pd
import streamlit as st

from hospital_sim.model import config, metrics, patients, simulate
from hospital_sim.staffing import scenarios

st.set_page_config(page_title="Outpatient queues", layout="wide")
st.title("Where did the waiting time go?")
st.caption(
    "Synthetic outpatient clinic · 08:00–18:00 · Minutes in queues exclude care."
)
cfg = config()
rosters = scenarios(cfg)
policy = st.sidebar.selectbox("Compare with fixed cover", list(rosters)[1:], index=4)
seed = st.sidebar.number_input("Day seed", 0, 10000, 12)
factor = st.sidebar.slider("Arrival rate (%)", 60, 150, 100, 10)
day = patients(cfg, seed, [x * factor / 100 for x in cfg["rates"]])
st.subheader(f"One day with {len(day)} patients")
if not day:
    st.stop()
for col, name in zip(st.columns(2), ["Fixed", policy]):
    roster = rosters[name]
    events = simulate(day, roster)
    m = metrics(day, events, roster)
    with col:
        st.markdown(f"**{name} · {m['staff_hours']} scheduled hours**")
        st.metric("Mean wait", f"{m['mean_wait']:.1f} min")
        st.caption(
            f"90th percentile {m['p90']:.1f} min · Final departure {m['minutes_after_close']:.0f} min after closing"
        )
        st.bar_chart(
            pd.Series({r: m[r + "_wait"] for r in roster}, name="Mean minutes")
        )
        st.dataframe(pd.DataFrame(roster, index=[f"{h:02}:00" for h in range(8, 18)]))
        with st.expander("Patient event log in minutes from opening"):
            st.dataframe(pd.DataFrame(events))
st.subheader("How consistent was the difference?")
st.caption(
    "Saved study of 100 paired days per comparison. The controls above only change the single day."
)
st.dataframe(
    pd.read_csv("results/comparison.csv")[
        ["demand", "policy", "mean_wait", "change", "low", "high", "p90"]
    ],
    hide_index=True,
)
st.caption(
    "Change is relative to fixed cover. Low and high give the 95% confidence limits in minutes."
)
