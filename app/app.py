"""Streamlit dashboard: EU pesticide risk, pesticide use and minor crops (EUROSTAT data)."""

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
GREEN = "#1b6b4a"
FONT = dict(family="Source Sans Pro, Arial, sans-serif", size=16, color="#222222")
GROUP_NAMES = {
    "GRP1": "Group 1 – low-risk",
    "GRP2": "Group 2 – approved",
    "GRP3": "Group 3 – candidates for substitution",
    "GRP4": "Group 4 – not approved",
}
GROUP_COLORS = dict(zip(GROUP_NAMES.values(), ["#2e9e5b", "#6b7f99", "#e08a1e", "#c0392b"]))
USE_COLORS = {"Fungicides": "#2b6f9e", "Herbicides": "#c9a227", "Insecticides": "#b5523b", "Other": "#a0a0a0"}


def style_chart(fig, height=450):
    """Same look for every Plotly chart."""
    fig.update_layout(font=FONT, height=height, margin=dict(l=0, r=0, t=10, b=0),
                      plot_bgcolor="white", legend_title=None)
    fig.update_xaxes(tickfont=dict(size=15), tickangle=0, showgrid=False)
    fig.update_yaxes(tickfont=dict(size=15), gridcolor="#e5e5e5")


def on_map_click():
    """A click on the map sets the country box (double-click on empty space = back to the EU)."""
    points = st.session_state["map"]["selection"]["points"]
    iso_to_geo = {iso: geo for geo, iso in ISO3.items()}
    st.session_state["country"] = iso_to_geo[points[0]["location"]] if points else "EU27_2020"


st.set_page_config(page_title="EU Minor Uses – Data Intelligence", page_icon="🌱", layout="wide")

con = sqlite3.connect(DB_PATH)
NAMES = pd.read_sql(
    "SELECT code, label FROM dimension_labels WHERE dataset_code = 'aei_hri' AND dimension = 'geo'", con
).set_index("code")["label"]
NAMES["EU27_2020"] = "EU-27"

LATEST = int(pd.read_sql(
    "SELECT MAX(year) AS y FROM fact_hri WHERE subst_cat = 'HRI1' AND value IS NOT NULL", con
)["y"][0])
last_update = pd.read_sql("SELECT MAX(updated) AS d FROM datasets", con)["d"][0][:10]

# HRI1 change vs 2015-17 for the EU and every country: one query, used by the headline, map and cards
countries = pd.read_sql(
    """
    SELECT geo,
           AVG(CASE WHEN year BETWEEN 2015 AND 2017 THEN value END) AS baseline,
           MAX(CASE WHEN year = ? THEN value END)                   AS latest
    FROM fact_hri
    WHERE subst_cat = 'HRI1'
    GROUP BY geo
    """,
    con,
    params=(LATEST,),
).set_index("geo")
countries["change_pct"] = (countries["latest"] / countries["baseline"] - 1) * 100
eu_change = countries.loc["EU27_2020", "change_pct"]
countries = countries.drop("EU27_2020")

# --- Page CSS ---
st.markdown(
    """
    <style>
    .hero { border-bottom: 3px solid #1b6b4a; padding: 0.4rem 0 1rem 0; margin-bottom: 1rem; }
    .hero-top { display: flex; align-items: center; gap: 0.9rem; }
    .hero-title { font-size: 2rem; font-weight: 700; color: #1b6b4a; }
    .hero-sub { font-size: 1.05rem; margin-top: 0.4rem; color: #333333; }
    .kicker { font-size: 0.8rem; font-weight: 700; letter-spacing: 0.12em; text-transform: uppercase;
              color: #1b6b4a; margin-top: 0.6rem; }
    .finding-head { font-size: 1.9rem; font-weight: 700; color: #1a1a1a; margin-top: 0.3rem; }
    .finding-head span { color: #1b6b4a; }
    .finding-sub { font-size: 1.05rem; color: #4a4a4a; max-width: 48rem; margin: 0.4rem 0 1.4rem 0; }
    .footer { margin-top: 3rem; padding: 1.5rem 2rem; background: #f3f6f4; border-top: 3px solid #1b6b4a;
              display: flex; flex-wrap: wrap; gap: 2rem; font-size: 0.85rem; color: #555555; }
    .footer div { flex: 1; min-width: 200px; }
    .footer b, .footer a { color: #1b6b4a; }
    </style>
    """,
    unsafe_allow_html=True,
)

# --- Header and key finding ---
target_text = "Already past" if eu_change <= -50 else "Still short of"
st.markdown(
    f"""
    <div class="hero">
      <div class="hero-top">
        <svg viewBox="0 0 60 60" width="52" height="52"><rect width="60" height="60" rx="14" fill="#1b6b4a"/>
          <path d="M16 44 C16 24 30 14 46 14 C46 32 36 46 16 44 Z" fill="#fff"/>
          <path d="M18 42 L38 22" stroke="#1b6b4a" stroke-width="3" stroke-linecap="round"/></svg>
        <div class="hero-title">EU Minor Uses – Data Intelligence</div>
      </div>
      <div class="hero-sub">Pesticide risk, pesticide use and minor crops in the EU, based on open EUROSTAT data.</div>
    </div>
    <div class="kicker">Key finding</div>
    <div class="finding-head">EU pesticide risk is down <span>{abs(eu_change):.0f}%</span> since 2015–17</div>
    <div class="finding-sub">{target_text} the Farm to Fork target of 50% ({LATEST} data).
      Some member states are far ahead, others have barely moved.</div>
    """,
    unsafe_allow_html=True,
)

# --- Country box + map (both set st.session_state["country"]) ---
options = ["EU27_2020"] + sorted(ISO3, key=lambda g: NAMES[g])
map_col, info_col = st.columns([3, 2])

with map_col:
    selected = st.selectbox(":material/search: Country", options, format_func=lambda g: NAMES[g], key="country")
    st.caption(":material/touch_app: Type a name above, or click a country on the map. "
               "Double-click an empty spot to go back to the EU.")

    countries["iso3"] = countries.index.map(ISO3)
    countries["name"] = countries.index.map(NAMES)
    fig = px.choropleth(countries, locations="iso3", color="change_pct", hover_name="name",
                        color_continuous_scale="RdYlGn_r", scope="europe")
    fig.update_geos(lataxis_range=[34, 71], lonaxis_range=[-11, 35], countrycolor="white")
    fig.update_traces(hovertemplate="<b>%{hovertext}</b><br>Change in HRI1: %{z:.0f}%<extra></extra>",
                      marker_line_color="white")
    fig.update_layout(font=FONT, height=550, margin=dict(l=0, r=0, t=0, b=0),
                      coloraxis_colorbar=dict(title=f"Change in HRI1<br>{LATEST} vs 2015–17", ticksuffix="%"))
    st.plotly_chart(fig, key="map", on_select=on_map_click, selection_mode="points", config={"scrollZoom": False})

name = NAMES[selected]
change = eu_change if selected == "EU27_2020" else countries.loc[selected, "change_pct"]

with info_col:
    st.header("European Union (EU-27)" if selected == "EU27_2020" else name)
    k1, k2 = st.columns(2)
    k3, k4 = st.columns(2)
    with k1.container(border=True):
        st.metric(f"Change in HRI1 ({LATEST} vs 2015–17)", f"{change:.0f}%")
        st.caption(f"{abs(change + 50):.0f} points {'beyond' if change <= -50 else 'short of'} the target")
    with k2.container(border=True):
        st.metric("Farm to Fork target", "-50%")
        st.caption("Reduction to reach by 2030")

    if selected == "EU27_2020":
        best = countries["change_pct"].idxmin()
        with k3.container(border=True):
            st.metric("Member states beyond target", f"{(countries['change_pct'].round(1) < -50).sum()} of 27")
            st.caption("Change below -50%")
        with k4.container(border=True):
            st.metric("Largest reduction", NAMES[best])
            st.caption(f"{countries.loc[best, 'change_pct']:.0f}% since 2015–17")
        st.caption("Showing the EU as a whole. Click a country on the map to see its own figures.")
    else:
        with k3.container(border=True):
            st.metric("Rank among 27", f"{int(countries['change_pct'].rank()[selected])} of 27")
            st.caption("1 = largest reduction")
        with k4.container(border=True):
            st.metric("Compared with the EU", f"{change - eu_change:+.0f} pts")
            st.caption(f"EU change: {eu_change:.0f}%")
        st.caption("Explore the sections below for the risk trend, substance groups, pesticide use and minor crops.")

# --- Sections ---
SECTIONS = ["📉 Risk trend", "🧪 Substance groups", "💧 Pesticide use", "🌱 Minor crops", "ℹ️ About & data"]
view = st.segmented_control("Section", SECTIONS, default=SECTIONS[0], label_visibility="collapsed") or SECTIONS[0]

if view == SECTIONS[0]:
    left, right = st.columns([1, 3])
    with left:
        with st.container(border=True):
            st.markdown(f"**{name}**")
            others = st.multiselect("Compare with", [g for g in options if g != selected],
                                    default=[] if selected == "EU27_2020" else ["EU27_2020"],
                                    format_func=lambda g: NAMES[g], max_selections=5)
            period = st.pills("Time horizon", ["Since 2011", "Since 2015"], default="Since 2011")
        compare = [selected] + others

        series = pd.read_sql(
            f"SELECT geo, year, value AS hri1 FROM fact_hri "
            f"WHERE subst_cat = 'HRI1' AND geo IN ({','.join('?' * len(compare))}) ORDER BY year",
            con,
            params=compare,
        )
        # Latest year vs the 3-year base that matches the time horizon (2011-13 or 2015-17)
        start = 2015 if period == "Since 2015" else 2011
        base = series[series["year"].between(start, start + 2)].groupby("geo")["hri1"].mean()
        last = series[series["year"] == LATEST].set_index("geo")["hri1"]
        drop = ((last / base - 1) * 100).dropna().sort_values()

        with st.container(border=True):
            if len(drop) == 1:
                st.metric("Change", NAMES[drop.index[0]], f"{drop.iloc[0]:.0f}%", delta_color="inverse")
            else:
                c1, c2 = st.columns(2)
                c1.metric("Largest drop", NAMES[drop.index[0]], f"{drop.iloc[0]:.0f}%", delta_color="inverse")
                c2.metric("Smallest drop", NAMES[drop.index[-1]], f"{drop.iloc[-1]:.0f}%", delta_color="inverse")
            st.caption(f"Change {LATEST} vs {start}–{str(start + 2)[2:]} average")

    series = series[series["year"] >= start]
    series["country"] = series["geo"].map(NAMES)
    with right.container(border=True):
        line = px.line(series, x="year", y="hri1", color="country", markers=True)
        line.update_traces(hovertemplate="%{fullData.name}, %{x}: %{y:.0f}<extra></extra>")
        style_chart(line)
        line.update_layout(xaxis_title="Year", xaxis_dtick=1, yaxis_rangemode="tozero",
                           yaxis_title="Pesticide risk index (HRI1)<br><sup>2011–2013 average = 100</sup>")
        st.plotly_chart(line, config={"scrollZoom": False})
        st.caption("Lower values mean lower risk. Each country is indexed to its own 2011–2013 level, "
                   "so the lines show trends, not absolute risk. Source: EUROSTAT (aei_hri).")

elif view == SECTIONS[1]:
    # EUROSTAT publishes the breakdown by substance group only for the EU
    if selected != "EU27_2020":
        st.info(f"EUROSTAT publishes the breakdown by group of substances only for the EU as a whole, "
                f"not for individual member states. Showing **EU-27** figures instead of {name}.")
    groups = pd.read_sql(
        "SELECT year, subst_cat, value FROM fact_hri "
        "WHERE geo = 'EU27_2020' AND subst_cat IN ('GRP1', 'GRP2', 'GRP3', 'GRP4') ORDER BY year",
        con,
    )
    groups["group"] = groups["subst_cat"].map(GROUP_NAMES)

    chart = px.line(groups, x="year", y="value", color="group", markers=True, color_discrete_map=GROUP_COLORS)
    chart.update_traces(line=dict(width=3), hovertemplate="Year %{x}<br>Index: %{y:.0f}<extra></extra>")
    style_chart(chart)
    chart.update_layout(xaxis_title="Year", xaxis_dtick=1, legend=dict(orientation="h", y=-0.25),
                        yaxis_title="Risk index by group<br><sup>2011–2013 average = 100</sup>")
    st.plotly_chart(chart, config={"scrollZoom": False})
    st.caption("HRI1 weights sales by hazard: Group 1 ×1, Group 2 ×8, Group 3 ×16, Group 4 ×64. "
               "A fall in Group 4 (withdrawn substances) therefore drives most of the overall decrease. "
               "Source: EUROSTAT (aei_hri).")

elif view == SECTIONS[2]:
    # Kg of active substance per crop and group, divided by the crop area of the same year (apro_cpsh1).
    # Cotton is "cotton seed" (I1150) in pesticide use but "cotton fibre" (I2300) in crop areas.
    use = pd.read_sql(
        """
        SELECT u.geo, u.year, l.label AS crop, u.pesticid, u.value / (a.value * 1000) AS kg_per_ha
        FROM fact_pesticide_use AS u
        JOIN dimension_labels AS l
          ON l.dataset_code = 'aei_pestuse' AND l.dimension = 'crops' AND l.code = u.crops
        JOIN fact_crop_production AS a
          ON  a.geo = u.geo AND a.year = u.year AND a.strucpro = 'AR_THS_HA' AND a.value > 0
          AND a.crops = CASE u.crops WHEN 'I1150' THEN 'I2300' ELSE u.crops END
        WHERE u.unit = 'KG' AND u.pesticid IN ('F', 'H', 'I', 'M', 'PGR', 'ZR')
        """,
        con,
    )
    use["group"] = use["pesticid"].map({"F": "Fungicides", "H": "Herbicides", "I": "Insecticides"}).fillna("Other")

    if selected == "EU27_2020":
        # No EU total exists: take each country's latest survey and the median over countries per crop
        latest = use[use["year"] == use.groupby("geo")["year"].transform("max")]
        per_country = latest.groupby(["geo", "crop"])["kg_per_ha"].sum(min_count=1).dropna()
        typical = per_country.groupby("crop").agg(["median", "size"])
        typical = typical[typical["size"] >= 5].sort_values("median").reset_index()

        st.subheader("Active substance per hectare in a typical member state")
        st.markdown("Median over the member states that surveyed the crop (at least 5), using each country's "
                    "most recent survey. EUROSTAT publishes no EU total for pesticide use. "
                    "**Select a country** to see its own figures by group of products.")
        chart = px.bar(typical, x="median", y="crop", orientation="h", color_discrete_sequence=[GREEN],
                       custom_data=["size"])
        chart.update_traces(hovertemplate="%{y}<br>%{x:.1f} kg/ha (median of %{customdata[0]} countries)"
                                          "<extra></extra>")
        style_chart(chart, height=120 + 32 * len(typical))
    else:
        country = use[use["geo"] == selected]
        years = sorted(country["year"].unique())
        year = st.pills("Survey year", years, default=years[-1]) or years[-1]
        data = country[country["year"] == year]
        # Confidential groups (no value) are named next to the crop, so a missing group is not read as zero use
        hidden = data[data["kg_per_ha"].isna()].groupby("crop")["group"].agg(lambda g: ", ".join(sorted(set(g))))
        data = data.groupby(["crop", "group"], as_index=False)["kg_per_ha"].sum(min_count=1).dropna()
        data["crop"] = data["crop"].map(lambda c: f"{c} ({hidden[c].lower()} confidential)" if c in hidden else c)
        top = data.groupby("crop")["kg_per_ha"].sum().nlargest(15).index
        data = data[data["crop"].isin(top)]

        st.subheader(f"Active substance per hectare in {name} ({year} survey)")
        st.markdown("Up to 15 crops with the highest use. Each country surveys its own selection of crops "
                    "every few years: **a missing crop was not surveyed**, which does not mean zero use. "
                    "Groups with confidential values are named next to the crop and are not in the bar.")
        chart = px.bar(data, x="kg_per_ha", y="crop", color="group", orientation="h",
                       color_discrete_map=USE_COLORS, category_orders={"group": list(USE_COLORS)})
        chart.update_traces(hovertemplate="%{y}<br>%{fullData.name}: %{x:.2f} kg/ha<extra></extra>")
        style_chart(chart, height=150 + 32 * len(top))
        chart.update_layout(legend=dict(orientation="h", x=0, y=1, yanchor="bottom"))

    chart.update_traces(marker_line_color="white", marker_line_width=1)
    chart.update_layout(xaxis_title="kg of active substance per hectare per year", yaxis_title=None)
    chart.update_xaxes(showgrid=True, gridcolor="#e5e5e5")
    chart.update_yaxes(showgrid=False, categoryorder="total ascending")
    st.plotly_chart(chart, config={"scrollZoom": False})
    st.caption("Source: EUROSTAT (aei_pestuse for kg of active substance, apro_cpsh1 for crop area).")

elif view == SECTIONS[3]:
    if selected == "EU27_2020":
        st.info("Select a country on the map to see crops that are **major there but minor in the EU** as a whole.")
    else:
        crops = pd.read_sql(
            """
            SELECT f.geo, f.crops, l.label, f.value AS area
            FROM fact_crop_production AS f
            JOIN dimension_labels AS l
              ON l.dataset_code = 'apro_cpsh1' AND l.dimension = 'crops' AND l.code = f.crops
            WHERE f.geo <> 'EU27_2020' AND f.strucpro = 'AR_THS_HA' AND f.year = ?
            """,
            con,
            params=(LATEST,),
        )
        # Keep single crops only (code like C1110) and only the most detailed level ("leaf"):
        # a code is dropped if another code starts with its prefix, so no area is counted twice.
        crops = crops[crops["crops"].str.fullmatch(r"[A-Z]\d{4}")]
        codes = set(crops["crops"])
        crops = crops[[not any(o != c and o.startswith(c.rstrip("0")) for o in codes) for c in crops["crops"]]]

        country_area = crops[crops["geo"] == selected].groupby("label")["area"].sum()
        eu_area = crops.groupby("label")["area"].sum()
        shares = pd.DataFrame({
            name: country_area / country_area.sum() * 100,
            "EU-27": eu_area / eu_area.sum() * 100,
        }).dropna()
        specific = shares[(shares[name] >= 1) & (shares["EU-27"] < 1)]
        specific = specific.loc[(specific[name] / specific["EU-27"]).sort_values().index]

        st.subheader(f"Crops that are major in {name} but minor in the EU ({LATEST})")
        if specific.empty:
            st.info(f"No crop covers at least 1% of the area in {name} while covering less than 1% in the EU.")
        else:
            bars = specific.reset_index().melt(id_vars="label", var_name="area_of", value_name="share")
            chart = px.bar(bars, x="share", y="label", color="area_of", barmode="group", orientation="h",
                           color_discrete_map={name: GREEN, "EU-27": "#b0b0b0"})
            chart.update_traces(hovertemplate="%{y}<br>%{x:.2f}% of crop area<extra></extra>")
            style_chart(chart, height=120 + 70 * len(specific))
            chart.update_layout(xaxis_title="Share of total crop area (%)", yaxis_title=None,
                                legend=dict(orientation="h", y=-0.2))
            chart.update_xaxes(showgrid=True, gridcolor="#e5e5e5")
            chart.update_yaxes(showgrid=False)
            st.plotly_chart(chart, config={"scrollZoom": False})

        st.caption("Leaf crop codes only (no double counting); EU = sum of the 27 member states. "
                   "Thresholds (≥1% nationally, <1% in the EU) are an analytical choice, not the regulatory "
                   f"definition of minor crops. {LATEST} areas may be estimates. Source: EUROSTAT (apro_cpsh1).")

else:
    st.subheader("Data sources")
    meta = pd.read_sql("SELECT dataset_code, title, updated, fetched_at, n_rows FROM datasets", con)
    meta["link"] = "https://ec.europa.eu/eurostat/databrowser/view/" + meta["dataset_code"] + "/default/table"
    meta["updated"] = meta["updated"].str[:10]
    meta["fetched_at"] = meta["fetched_at"].str[:10]
    st.dataframe(
        meta,
        hide_index=True,
        column_config={
            "dataset_code": "Dataset",
            "title": "Title",
            "updated": "Last updated by EUROSTAT",
            "fetched_at": "Downloaded",
            "n_rows": st.column_config.NumberColumn("Rows", format="%d"),
            "link": st.column_config.LinkColumn("Source", display_text="Open in EUROSTAT"),
        },
    )

    st.subheader("Method & caveats")
    st.markdown(
        """
- **HRI1** (Harmonised Risk Indicator 1) weights pesticide sales by hazard group. Each country is indexed to its
  **own** 2011–2013 average (= 100), so the indicator compares **trends**, not absolute risk levels, between countries.
- The **Farm to Fork target** (-50% by 2030) is measured against the **2015–2017** average.
- The breakdown of HRI1 **by group of substances** is published by EUROSTAT **only for the EU as a whole**.
- **Pesticide use** (kg of active substance per crop) comes from national surveys: each country chooses its crops and
  surveys them every few years, so years and crops differ between countries and there is no EU total.
  Use per hectare = kg of active substance / crop area of the same year (`apro_cpsh1`).
- About **24%** of pesticide sales values are **confidential** and stored as missing (never as zero).
  EUROSTAT does not publish an EU total for pesticide sales.
- **Minor crops:** only leaf crop codes are used (no double counting); the EU figure is the sum of the 27 member states.
  The thresholds (≥1% nationally, <1% in the EU) are an analytical choice, **not** the regulatory definition of minor crops.
- Crop areas for the most recent years are often **estimates** (EUROSTAT flag `e`) and may be revised.
        """
    )

    st.subheader("About this project")
    st.markdown(
        """
An independent data project on pesticide risk, pesticide use and minor crops in the EU.
Built with **Python** (pandas, requests), **SQLite**, **Plotly** and **Streamlit**, using the EUROSTAT Statistics API.
The full pipeline (download → database → validation → analysis → dashboard) is reproducible from the source code.
        """
    )

# --- Footer ---
st.markdown(
    f"""
    <div class="footer">
      <div><b>About</b><br>
        Independent portfolio project on pesticide risk, pesticide use and minor crops in the EU.
        Not affiliated with EPPO or EUROSTAT.</div>
      <div><b>Data</b><br>
        <a href="https://ec.europa.eu/eurostat" target="_blank">EUROSTAT</a> (aei_hri, aei_fm_salpest09, aei_pestuse, apro_cpsh1),
        reused under its open data policy.<br>
        Data year {LATEST} (baseline 2015–17) · last update {last_update}</div>
      <div><b>Code</b><br>
        <a href="https://github.com/SteliosChri/eu-minor-uses-data-intelligence" target="_blank">GitHub repository</a>
        – Python, SQLite, Plotly, Streamlit.</div>
    </div>
    """,
    unsafe_allow_html=True,
)
