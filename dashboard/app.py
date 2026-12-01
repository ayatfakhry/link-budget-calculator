"""Link budget calculator (Streamlit). Run from the repository root: streamlit run dashboard/app.py"""
import pathlib
import sys

import altair as alt
import numpy as np
import pandas as pd
import streamlit as st

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import data  # noqa: E402
from linkbudget import link_budget, required_ebn0_db, system_noise_temp_k  # noqa: E402

st.set_page_config(page_title="Link budget calculator", layout="wide")
EX, AT, PS = data.examples()["value"], data.atmosphere()["value"], data.passes()["value"]
st.title("Will the downlink close?")
names = [c["name"] for c in EX["cases"]]
c = EX["cases"][names.index(st.selectbox("Start from an example", names, index=1))]
p = c["inputs"]
col = st.columns(4)
freq = col[0].number_input("Frequency (MHz)", value=p["freq_hz"] / 1e6) * 1e6
pw = col[1].number_input("Transmit power (W)", value=float(p["tx_power_w"]), min_value=1e-3)
alt_km = col[2].number_input("Altitude (km)", value=float(p["alt_km"]))
elev = col[3].slider("Elevation (deg)", 5, 90, int(p["elev_deg"]))
col = st.columns(4)
rxg = col[0].number_input("Receive gain (dBi)", value=round(p["rx_gain_dbi"], 2))
tant = col[1].number_input("Antenna temperature (K)", value=float(c["antenna_temp_k"]))
nf = col[2].number_input("LNA noise figure (dB)", value=float(c["lna_noise_figure_db"]))
rate = col[3].number_input("Data rate (bit/s)", value=float(p["data_rate_bps"]), min_value=1.0)
col = st.columns(3)
site = col[0].selectbox("ITU-R site", ["none"] + AT["sites"])
band = col[1].selectbox("Band table", list(AT["bands"]), index=0 if freq < 5e9 else 1)
pk = col[2].selectbox("Loss exceeded (% of the year)", AT["p_keys"], index=1)
tab = AT["tables"].get(f"{site}|{band}|{pk}")
els = np.arange(5, 91)


def margin(e, with_atm):
    loss = np.interp(e, AT["elevation"], tab["total"]) if (with_atm and tab) else 0.0
    noise = np.interp(e, AT["elevation"], tab["noise"]) if (with_atm and tab) else 0.0
    b = link_budget(tx_power_w=pw, tx_gain_dbi=p["tx_gain_dbi"], tx_loss_db=p["tx_loss_db"], freq_hz=freq, alt_km=alt_km, elev_deg=float(e),
                    other_losses_db=p["other_losses_db"] + loss, rx_gain_dbi=rxg, system_temp_k=system_noise_temp_k(tant + noise, nf),
                    data_rate_bps=rate, required_ebn0_db=required_ebn0_db(EX["target_ber"]), implementation_loss_db=p["implementation_loss_db"])
    return b["margin_db"]


m = margin(elev, True)
st.metric("Margin at this elevation", f"{m:+.2f} dB", help="Positive: the link closes")
df = pd.DataFrame({"elevation": els, "free space": [margin(e, False) for e in els]})
if tab:
    df["with ITU-R losses"] = [margin(e, True) for e in els]
st.altair_chart(alt.Chart(df.melt("elevation", var_name="case", value_name="margin")).mark_line().encode(
    x=alt.X("elevation:Q", title="elevation (deg)"), y=alt.Y("margin:Q", title="margin (dB)"), color="case:N").properties(height=280), width="stretch")
st.subheader(f"Three days of passes over {PS['site']}")
rows = []
for name, L in PS["links"].items():
    for case in ("free_space", "itu_p0.1"):
        x = L[case]
        rows.append(dict(link=name, case=case, passes=len(x["passes"]), minutes_up=round(x["up_s"] / 60), gbit=round(x["volume_gbit"], 1),
                         lowest_margin_db=round(min(q["min_margin_db"] for q in x["passes"]), 2)))
st.dataframe(pd.DataFrame(rows), hide_index=True, width="stretch")
st.caption("Sources: `results/examples.json`, `results/atmosphere.json`, `results/passes.json`")
st.subheader("Limits")
for line in data.limits():
    st.markdown(f"- {line}")
