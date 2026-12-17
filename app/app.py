"""Streamlit dashboard: EU pesticide risk and minor crops (EUROSTAT data)."""

import sqlite3
from pathlib import Path

import pandas as pd
import plotly.express as px
import streamlit as st

DB_PATH = Path(__file__).resolve().parent.parent / "data" / "processed" / "mucf_eurostat.db"

# EUROSTAT country codes -> ISO-3 codes used by the map
ISO3 = {
    "AT": "AUT", "BE": "BEL", "BG": "BGR", "CY": "CYP", "CZ": "CZE", "DE": "DEU",
    "DK": "DNK", "EE": "EST", "EL": "GRC", "ES": "ESP", "FI": "FIN", "FR": "FRA",
    "HR": "HRV", "HU": "HUN", "IE": "IRL", "IT": "ITA", "LT": "LTU", "LU": "LUX",
    "LV": "LVA", "MT": "MLT", "NL": "NLD", "PL": "POL", "PT": "PRT", "RO": "ROU",
    "SE": "SWE", "SI": "SVN", "SK": "SVK",
}
# ISO-3 -> EUROSTAT code (the reverse of ISO3), used to read map clicks
GEO_FROM_ISO3 = {iso: geo for geo, iso in ISO3.items()}

# Visual style (own palette, used by every chart)
GREEN = "#1b6b4a"      # main data line
GREY = "#555555"       # targets and reference lines
FONT = dict(family="Source Sans Pro, Arial, sans-serif", size=16, color="#222222")

st.set_page_config(page_title="EU Minor Uses – Data Intelligence", page_icon="🌱", layout="wide")

st.title("EU Minor Uses – Data Intelligence")
st.write("Pesticide risk trends and minor crops in the EU, based on EUROSTAT data. "
         "**Click a country on the map** to explore it; double-click an empty area to return to the EU.")

con = sqlite3.connect(DB_PATH)
NAMES = pd.read_sql(
    "SELECT code, label FROM dimension_labels WHERE dataset_code = 'aei_hri' AND dimension = 'geo'",
    con,
).set_index("code")["label"]

# --- Map: change in HRI1 per country (2024 vs 2015-2017 baseline) ---
countries = pd.read_sql(
    """
    SELECT geo,
           AVG(CASE WHEN year BETWEEN 2015 AND 2017 THEN value END) AS baseline,
           MAX(CASE WHEN year = 2024 THEN value END)                AS hri1_2024
    FROM fact_hri
    WHERE subst_cat = 'HRI1' AND geo <> 'EU27_2020'
    GROUP BY geo
    """,
    con,
)
countries["change_pct"] = (countries["hri1_2024"] / countries["baseline"] - 1) * 100
countries["iso3"] = countries["geo"].map(ISO3)
countries["name"] = countries["geo"].map(NAMES)

fig = px.choropleth(
    countries,
    locations="iso3",
    color="change_pct",
    hover_name="name",
    color_continuous_scale="RdYlGn_r",
    scope="europe",
)
fig.update_geos(
    lataxis_range=[34, 71],
    lonaxis_range=[-11, 35],
    showcountries=True,
    countrycolor="white",
)
fig.update_layout(
    font=FONT,
    height=550,
    margin=dict(l=0, r=0, t=0, b=0),
    coloraxis_colorbar=dict(title="Change in HRI1<br>vs 2015–17 (%)"),
)
map_col, info_col = st.columns([3, 2])

with map_col:
    event = st.plotly_chart(fig, on_select="rerun", selection_mode="points", config={"scrollZoom": False})

# --- Selected country (or the EU when nothing is selected) ---
points = event.selection.points
selected = GEO_FROM_ISO3[points[0]["location"]] if points else "EU27_2020"
name = NAMES[selected]

with info_col:
    st.header(name)
    if selected == "EU27_2020":
        st.write("Showing the **EU as a whole**. Click a country on the map to see its own figures.")
    else:
        row = countries.set_index("geo").loc[selected]
        st.metric("Change in HRI1 (2024 vs 2015–17)", f"{row['change_pct']:.0f}%")
        st.write("Explore the tabs below for the risk trend, substance groups and minor crops.")

tab_risk, tab_groups, tab_crops, tab_about = st.tabs(
    ["📉 Risk trend", "🧪 Substance groups", "🌱 Minor crops", "ℹ️ About & data"]
)

# --- Tab 1: HRI1 trend and key figures ---
with tab_risk:
    series = pd.read_sql(
        "SELECT year, value AS hri1 FROM fact_hri WHERE geo = ? AND subst_cat = 'HRI1' ORDER BY year",
        con,
        params=(selected,),
    )
    series["year"] = series["year"].astype(str)

    hri = series.set_index("year")["hri1"]
    baseline = hri[["2015", "2016", "2017"]].mean()
    latest = hri["2024"]
    change = (latest / baseline - 1) * 100

    col1, col2, col3 = st.columns(3)
    col1.metric("Baseline 2015–17", f"{baseline:.0f}")
    col2.metric("HRI1 2024", f"{latest:.0f}")
    col3.metric("Change vs baseline", f"{change:.0f}%")

    if change <= -50:
        st.success("Farm to Fork target (-50%) already met.")
    else:
        st.warning(f"Not yet at the Farm to Fork target (-50%): {change + 50:.0f} points to go.")

    target = baseline * 0.5

    line = px.line(series, x="year", y="hri1", markers=True)
    line.update_traces(
        line=dict(color=GREEN, width=3),
        marker=dict(size=8),
        hovertemplate="Year %{x}<br>Risk index: %{y:.0f}<extra></extra>",
    )
    line.add_hline(
        y=target,
        line_dash="dash",
        line_color=GREY,
        annotation_text=f"Farm to Fork target 2030: {target:.0f}",
        annotation_position="bottom left",
        annotation_font=dict(size=15, color=GREY),
    )
    line.update_layout(
        font=FONT,
        height=450,
        margin=dict(l=0, r=0, t=10, b=0),
        xaxis_title="Year",
        yaxis_title="Pesticide risk index (HRI1)<br><sup>2011–2013 average = 100</sup>",
        yaxis_range=[0, max(series["hri1"].max(), 100) * 1.1],
        plot_bgcolor="white",
    )
    line.update_xaxes(tickfont=dict(size=15), tickangle=0, showgrid=False)
    line.update_yaxes(tickfont=dict(size=15), gridcolor="#e5e5e5")
    st.plotly_chart(line, config={"scrollZoom": False})
    st.caption("Lower values mean lower risk. Each country is indexed to its own 2011–2013 level.")

# --- Tab 2: substance groups (next step) ---
with tab_groups:
    st.info("Coming next: HRI1 by group of active substances for the selected country.")

# --- Tab 3: minor crops (next step) ---
with tab_crops:
    st.info("Coming next: crops that are major in the selected country but minor in the EU.")

# --- Tab 4: about & data (next step) ---
with tab_about:
    st.info("Coming next: data sources, update dates and methodological notes.")

st.divider()
st.caption("Independent portfolio project – not affiliated with EPPO. Data: EUROSTAT.")