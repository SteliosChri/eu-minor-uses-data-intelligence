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

# Groups of active substances: readable names and meaningful colours
GROUP_NAMES = {
    "GRP1": "Group 1 – low-risk",
    "GRP2": "Group 2 – approved",
    "GRP3": "Group 3 – candidates for substitution",
    "GRP4": "Group 4 – not approved",
}
GROUP_COLORS = {
    "Group 1 – low-risk": "#2e9e5b",
    "Group 2 – approved": "#6b7f99",
    "Group 3 – candidates for substitution": "#e08a1e",
    "Group 4 – not approved": "#c0392b",
}


def is_leaf(code, codes):
    """A crop code is a leaf if no other code starts with its prefix (no double counting)."""
    prefix = code.rstrip("0")
    return not any(other != code and other.startswith(prefix) for other in codes)


def style_chart(fig, height=450):
    """Apply the shared look to a Plotly chart: font, white background, light grid."""
    fig.update_layout(
        font=FONT,
        height=height,
        margin=dict(l=0, r=0, t=10, b=0),
        plot_bgcolor="white",
        legend_title=None,
    )
    fig.update_xaxes(tickfont=dict(size=15), tickangle=0, showgrid=False)
    fig.update_yaxes(tickfont=dict(size=15), gridcolor="#e5e5e5")
    return fig


def on_map_click():
    """When a country is clicked on the map, write it into the country picker (one source of truth)."""
    points = st.session_state["map"]["selection"]["points"]
    st.session_state["country"] = GEO_FROM_ISO3[points[0]["location"]] if points else "EU27_2020"


st.set_page_config(page_title="EU Minor Uses – Data Intelligence", page_icon="🌱", layout="wide")

con = sqlite3.connect(DB_PATH)
NAMES = pd.read_sql(
    "SELECT code, label FROM dimension_labels WHERE dataset_code = 'aei_hri' AND dimension = 'geo'",
    con,
).set_index("code")["label"]

# Most recent year with HRI1 data: computed from the data, never typed by hand
LATEST = int(pd.read_sql(
    "SELECT MAX(year) AS y FROM fact_hri WHERE subst_cat = 'HRI1' AND value IS NOT NULL", con
)["y"][0])

# --- Header banner (own HTML/CSS: we define the classes, so Streamlit updates cannot break it) ---
last_update = pd.read_sql("SELECT MAX(updated) AS d FROM datasets", con)["d"][0][:10]

st.markdown(
    """
    <style>
    .hero {
        background: linear-gradient(135deg, #1b6b4a 0%, #2e9e5b 100%);
        color: white;
        padding: 1.6rem 2rem;
        border-radius: 12px;
        margin-bottom: 1rem;
    }
    .hero-title { font-size: 2.2rem; font-weight: 700; line-height: 1.2; }
    .hero-sub   { font-size: 1.05rem; margin-top: 0.4rem; color: #e8f3ec; }
    .hero-meta  { font-size: 0.85rem; margin-top: 0.8rem; opacity: 0.85; }
    /* KPI cards: containers created with key="kpi_..." get the stable class "st-key-kpi_..." */
    div[class*="st-key-kpi"] {
        background: #f3f6f4;
        border-left: 5px solid #1b6b4a !important;
        border-radius: 10px;
    }
    </style>
    """,
    unsafe_allow_html=True,
)
st.markdown(
    f"""
    <div class="hero">
      <div class="hero-title">EU Minor Uses – Data Intelligence</div>
      <div class="hero-sub">Pesticide risk trends and minor crops in the EU, based on open EUROSTAT data.</div>
      <div class="hero-meta">Click a country on the map to explore it · double-click an empty area to return to the EU
        · Data updated by EUROSTAT: {last_update}</div>
    </div>
    """,
    unsafe_allow_html=True,
)

# --- Sidebar: country picker (alternative to the map: works on mobile and with a keyboard) ---
with st.sidebar:
    st.logo(str(Path(__file__).parent / "assets" / "logo.svg"), size="large")
    st.caption("Data intelligence on pesticide risk and minor crops in the EU.")

    options = ["EU27_2020"] + sorted(ISO3, key=lambda g: NAMES[g])
    picked = st.selectbox(
        ":material/search: Search country",
        options,
        format_func=lambda g: "European Union (EU-27)" if g == "EU27_2020" else NAMES[g],
        key="country",
        placeholder="Type a country name…",
    )
    st.caption("Type to search, or click a country on the map.")

    st.divider()
    st.markdown(f"**Data:** EUROSTAT  \n**Data year:** {LATEST} (baseline 2015–17)  \n**Last update:** {last_update}")
    st.link_button("View code on GitHub", "https://github.com/SteliosChri/eu-minor-uses-data-intelligence")

# --- Headline: the key message, computed from the data ---
eu = pd.read_sql(
    """
    SELECT AVG(CASE WHEN year BETWEEN 2015 AND 2017 THEN value END) AS baseline,
           MAX(CASE WHEN year = ? THEN value END)                   AS latest
    FROM fact_hri
    WHERE geo = 'EU27_2020' AND subst_cat = 'HRI1'
    """,
    con,
    params=(LATEST,),
).iloc[0]
eu_change = (eu["latest"] / eu["baseline"] - 1) * 100

target_status = "beyond" if eu_change <= -50 else "not yet at"
st.success(
    f"**Key finding:** EU pesticide risk (HRI1) is **{eu_change:.0f}%** compared with its 2015–17 level in {LATEST}, "
    f"{target_status} the Farm to Fork target of -50%. Progress differs widely between member states."
)

# --- Map: change in HRI1 per country (latest year vs 2015-2017 baseline) ---
countries = pd.read_sql(
    """
    SELECT geo,
           AVG(CASE WHEN year BETWEEN 2015 AND 2017 THEN value END) AS baseline,
           MAX(CASE WHEN year = ? THEN value END)                   AS latest
    FROM fact_hri
    WHERE subst_cat = 'HRI1' AND geo <> 'EU27_2020'
    GROUP BY geo
    """,
    con,
    params=(LATEST,),
)
countries["change_pct"] = (countries["latest"] / countries["baseline"] - 1) * 100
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
fig.update_traces(
    hovertemplate="<b>%{hovertext}</b><br>Change in HRI1: %{z:.0f}%<extra></extra>",
    marker_line_color="white",
)
fig.update_layout(
    font=FONT,
    height=550,
    margin=dict(l=0, r=0, t=0, b=0),
    coloraxis_colorbar=dict(title=f"Change in HRI1<br>{LATEST} vs 2015–17", ticksuffix="%"),
)
map_col, info_col = st.columns([3, 2])

with map_col:
    st.plotly_chart(fig, key="map", on_select=on_map_click, selection_mode="points", config={"scrollZoom": False})

# --- Selected country (or the EU when nothing is selected) ---
selected = picked
name = "European Union (EU-27)" if selected == "EU27_2020" else NAMES[selected]

with info_col:
    st.header(name)

    # Key figures for the selection (works for the EU and for any country)
    key = pd.read_sql(
        """
        SELECT AVG(CASE WHEN year BETWEEN 2015 AND 2017 THEN value END) AS baseline,
               MAX(CASE WHEN year = ? THEN value END)                   AS latest
        FROM fact_hri
        WHERE geo = ? AND subst_cat = 'HRI1'
        """,
        con,
        params=(LATEST, selected),
    ).iloc[0]
    key_change = (key["latest"] / key["baseline"] - 1) * 100

    k1, k2 = st.columns(2)
    with k1.container(border=True, key="kpi_1"):
        st.metric(
            f"Change in HRI1 ({LATEST} vs 2015–17)",
            f"{key_change:.0f}%",
            delta=f"{key_change + 50:.0f} pts vs target",
            delta_color="inverse",
        )
    with k2.container(border=True, key="kpi_2"):
        st.metric("Farm to Fork target", "-50%", delta="by 2030", delta_color="off")

    # Second row: context among the 27 member states
    k3, k4 = st.columns(2)
    if selected == "EU27_2020":
        beyond = (countries["change_pct"].round(1) < -50).sum()
        best = countries.sort_values("change_pct").iloc[0]
        with k3.container(border=True, key="kpi_3"):
            st.metric("Member states beyond target", f"{beyond} of 27")
        with k4.container(border=True, key="kpi_4"):
            st.metric("Largest reduction", best["name"], delta=f"{best['change_pct']:.0f}%", delta_color="off")
    else:
        rank = int(countries["change_pct"].rank().loc[countries["geo"] == selected].iloc[0])
        with k3.container(border=True, key="kpi_5"):
            st.metric("Rank among 27", f"{rank} of 27", delta="1 = largest reduction", delta_color="off")
        with k4.container(border=True, key="kpi_6"):
            st.metric(
                "Compared with the EU",
                f"{key_change - eu_change:+.0f} pts",
                delta="vs EU change",
                delta_color="off",
            )


    if selected == "EU27_2020":
        st.caption("Showing the EU as a whole. Click a country on the map to see its own figures.")
    else:
        st.caption("Explore the sections below for the risk trend, substance groups and minor crops.")

# --- Section menu: real buttons (official Streamlit widget, styled by the theme) ---
SECTIONS = ["📉 Risk trend", "🧪 Substance groups", "🌱 Minor crops", "ℹ️ About & data"]
view = st.segmented_control("Section", SECTIONS, default=SECTIONS[0], label_visibility="collapsed")
if view is None:  # clicking the active button unselects it: fall back to the first section
    view = SECTIONS[0]

# --- Tab 1: HRI1 trend and key figures ---
if view == SECTIONS[0]:
    series = pd.read_sql(
        "SELECT year, value AS hri1 FROM fact_hri WHERE geo = ? AND subst_cat = 'HRI1' ORDER BY year",
        con,
        params=(selected,),
    )
    series["year"] = series["year"].astype(str)

    hri = series.set_index("year")["hri1"]
    baseline = hri[["2015", "2016", "2017"]].mean()
    latest = hri[str(LATEST)]
    change = (latest / baseline - 1) * 100

    col1, col2, col3 = st.columns(3)
    with col1.container(border=True, key="kpi_7"):
        st.metric("Baseline 2015–17", f"{baseline:.0f}")
    with col2.container(border=True, key="kpi_8"):
        st.metric(f"HRI1 {LATEST}", f"{latest:.0f}")
    with col3.container(border=True, key="kpi_9"):
        st.metric("Change vs baseline", f"{change:.0f}%")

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
    style_chart(line)
    line.update_layout(
        xaxis_title="Year",
        yaxis_title="Pesticide risk index (HRI1)<br><sup>2011–2013 average = 100</sup>",
        yaxis_range=[0, max(series["hri1"].max(), 100) * 1.1],
    )
    st.plotly_chart(line, config={"scrollZoom": False})
    st.caption(
        "Lower values mean lower risk. Each country is indexed to its own 2011–2013 level. "
        "Source: EUROSTAT (aei_hri)."
    )

# --- Tab 2: substance groups ---
elif view == SECTIONS[1]:
    groups_sql = """
        SELECT year, subst_cat, value
        FROM fact_hri
        WHERE geo = ? AND subst_cat IN ('GRP1', 'GRP2', 'GRP3', 'GRP4')
        ORDER BY year
    """
    groups = pd.read_sql(groups_sql, con, params=(selected,))

    if groups.empty:
        st.info(
            f"EUROSTAT publishes the breakdown by group of substances only for the EU as a whole, "
            f"not for individual member states. Showing **EU-27** figures instead of {name}."
        )
        groups = pd.read_sql(groups_sql, con, params=("EU27_2020",))

    groups["year"] = groups["year"].astype(str)
    groups["group"] = groups["subst_cat"].map(GROUP_NAMES)

    chart = px.line(
        groups, x="year", y="value", color="group", markers=True,
        color_discrete_map=GROUP_COLORS,
    )
    chart.update_traces(line=dict(width=3), hovertemplate="Year %{x}<br>Index: %{y:.0f}<extra></extra>")
    style_chart(chart)
    chart.update_layout(
        xaxis_title="Year",
        yaxis_title="Risk index by group<br><sup>2011–2013 average = 100</sup>",
        legend=dict(orientation="h", y=-0.25),
    )
    st.plotly_chart(chart, config={"scrollZoom": False})
    st.caption(
        "HRI1 weights sales by hazard: Group 1 ×1, Group 2 ×8, Group 3 ×16, Group 4 ×64. "
        "A fall in Group 4 (withdrawn substances) therefore drives most of the overall decrease. "
        "Source: EUROSTAT (aei_hri)."
    )

# --- Tab 3: minor crops ---
elif view == SECTIONS[2]:
    if selected == "EU27_2020":
        st.info("Select a country on the map to see crops that are **major there but minor in the EU** as a whole.")
    else:
        crops = pd.read_sql(
            """
            SELECT f.geo, f.crops, l.label, f.value AS area
            FROM fact_crop_production AS f
            JOIN dimension_labels AS l
              ON  l.dataset_code = 'apro_cpsh1'
              AND l.dimension = 'crops'
              AND l.code = f.crops
            WHERE f.geo <> 'EU27_2020' AND f.strucpro = 'AR_THS_HA' AND f.year = ?
            """,
            con,
            params=(LATEST,),
        )
        crops = crops[crops["crops"].str.fullmatch(r"[A-Z]\d{4}")]
        codes = set(crops["crops"])
        crops = crops[crops["crops"].apply(lambda c: is_leaf(c, codes))]

        country_area = crops[crops["geo"] == selected].groupby("label")["area"].sum()
        eu_area = crops.groupby("label")["area"].sum()

        shares = pd.DataFrame({
            name: country_area / country_area.sum() * 100,
            "EU-27": eu_area / eu_area.sum() * 100,
        }).dropna()
        specific = shares[(shares[name] >= 1) & (shares["EU-27"] < 1)].copy()
        specific["ratio"] = specific[name] / specific["EU-27"]
        specific = specific.sort_values("ratio")

        st.subheader(f"Crops that are major in {name} but minor in the EU ({LATEST})")
        if specific.empty:
            st.info(f"No crop covers at least 1% of the area in {name} while covering less than 1% in the EU.")
        else:
            bars = specific.reset_index().melt(
                id_vars="label", value_vars=[name, "EU-27"], var_name="area_of", value_name="share"
            )
            chart = px.bar(
                bars, x="share", y="label", color="area_of", barmode="group", orientation="h",
                color_discrete_map={name: GREEN, "EU-27": "#b0b0b0"},
            )
            chart.update_traces(hovertemplate="%{y}<br>%{x:.2f}% of crop area<extra></extra>")
            style_chart(chart, height=120 + 70 * len(specific))
            chart.update_layout(
                xaxis_title="Share of total crop area (%)",
                yaxis_title=None,
                legend=dict(orientation="h", y=-0.2),
            )
            chart.update_xaxes(showgrid=True, gridcolor="#e5e5e5")
            chart.update_yaxes(showgrid=False)
            st.plotly_chart(chart, config={"scrollZoom": False})

        st.caption(
            "Leaf crop codes only (no double counting); EU = sum of the 27 member states. "
            "Thresholds (≥1% nationally, <1% in the EU) are an analytical choice, not the regulatory definition of minor crops. "
            f"{LATEST} areas may be estimates. Source: EUROSTAT (apro_cpsh1)."
        )

# --- Tab 4: about & data ---
elif view == SECTIONS[3]:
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
An independent data project on pesticide risk and minor crops in the EU.
Built with **Python** (pandas, requests), **SQLite**, **Plotly** and **Streamlit**, using the EUROSTAT Statistics API.
The full pipeline (download → database → validation → analysis → dashboard) is reproducible from the source code.
        """
    )

# --- Footer (own HTML/CSS) ---
st.markdown(
    """
    <style>
    .footer {
        margin-top: 3rem;
        padding: 1.5rem 2rem;
        background: #f3f6f4;
        border-top: 3px solid #1b6b4a;
        border-radius: 0 0 12px 12px;
        display: flex;
        flex-wrap: wrap;
        gap: 2rem;
        justify-content: space-between;
        font-size: 0.85rem;
        color: #555555;
    }
    .footer-col { flex: 1; min-width: 200px; }
    .footer-title { font-weight: 700; color: #1b6b4a; margin-bottom: 0.3rem; }
    .footer a { color: #1b6b4a; }
    </style>
    <div class="footer">
      <div class="footer-col">
        <div class="footer-title">About</div>
        Independent portfolio project on pesticide risk and minor crops in the EU.
        Not affiliated with EPPO or EUROSTAT.
      </div>
      <div class="footer-col">
        <div class="footer-title">Data</div>
        <a href="https://ec.europa.eu/eurostat" target="_blank">EUROSTAT</a> (aei_hri, aei_fm_salpest09, apro_cpsh1),
        reused under its open data policy.
      </div>
      <div class="footer-col">
        <div class="footer-title">Code</div>
        <a href="https://github.com/SteliosChri/eu-minor-uses-data-intelligence" target="_blank">GitHub repository</a>
        – Python, SQLite, Plotly, Streamlit.
      </div>
    </div>
    """,
    unsafe_allow_html=True,
)