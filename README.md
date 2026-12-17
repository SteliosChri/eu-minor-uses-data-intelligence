# EU Minor Uses – Data Intelligence

[![tests](https://github.com/SteliosChri/eu-minor-uses-data-intelligence/actions/workflows/tests.yml/badge.svg)](https://github.com/SteliosChri/eu-minor-uses-data-intelligence/actions/workflows/tests.yml)

A reproducible data pipeline and interactive dashboard on **pesticide risk**, **pesticide use** and **minor crops** in the EU,
built on open **EUROSTAT** data. It explores questions relevant to minor-use coordination
(e.g. the work of the EU Minor Uses Coordination Facility).

**▶ Live dashboard: [eu-minor-uses.streamlit.app](https://eu-minor-uses.streamlit.app/)**

![Dashboard](outputs/figures/dashboard.png)

## Key findings

1. **The EU met its 2030 risk target early.** The Harmonised Risk Indicator 1 (HRI1) fell to 41 in 2024,
   **-56%** vs the 2015–2017 baseline, below the Farm to Fork target (-50%) since 2022.
2. **The fall is driven by withdrawals.** Sales of non-approved substances (Group 4, weight ×64) dropped by
   **97%**, while candidates for substitution (Group 3) have stayed flat since 2011. HRI1 rose again in 2024.
3. **Progress is uneven.** 14 member states are beyond the target; others, such as Austria, Latvia and Sweden,
   are around -24%. Greece is at **-48%**, after a large reduction before 2015.
4. **Crops that are major nationally can be minor at EU level.** In Greece, cotton covers 8.6% of the crop area
   vs 0.3% in the EU (×31), followed by table olives and dry pulses – small markets at EU level, at higher risk of
   lacking authorised plant protection products.
5. **Vineyards and orchards are treated far more intensively than cereals.** In the national pesticide use surveys,
   the median member state uses 26 kg of active substance per hectare on wine grapes and 11 kg on apples, against
   0.6 kg on cereals. The surveys cover each country's own selection of crops: of the five Greek crops above,
   only cotton is surveyed on its own.

![Pesticide use per hectare by crop](outputs/figures/pesticide_use_per_ha.png)

![HRI1 by group of active substances](outputs/figures/hri1_eu_groups.png)

## Interactive dashboard

A Streamlit app with a clickable EU map. Pick a country on the map or in the search box; every section follows it:

| Tab | Content |
|---|---|
| Risk trend | HRI1 over time, compared with other countries, since 2011 or since 2015 |
| Substance groups | HRI1 by group of active substances (EU level, as published by EUROSTAT) |
| Pesticide use | Kg of active substance per hectare by crop and group of products, for each survey year |
| Minor crops | Crops that are major in the selected country but minor in the EU |
| About & data | Data sources and update dates (live from the audit log), method and caveats |

## Pipeline

```text
EUROSTAT API ──> src/eurostat_client.py ──> scripts/01_ingest_eurostat.py ──> SQLite database
 (JSON-stat)      fetch + parse, keeps        EU-27, chunked by country,        facts, labels,
                  confidential flags          idempotent load, audit log        audit log
                                                                                    │
                       notebooks/02_validation.ipynb  <─────────────────────────────┤
                       notebooks/03_analysis.ipynb    <─────────────────────────────┤
                       app/app.py (Streamlit)         <─────────────────────────────┘
```

## Quick start

Requires Python 3.12.

```bash
python -m venv .venv
.venv\Scripts\activate            # Windows (macOS/Linux: source .venv/bin/activate)
pip install -r requirements.txt
python scripts/01_ingest_eurostat.py   # downloads the data and builds the database (~2 min)
streamlit run app/app.py
python -m pytest                       # runs the unit tests (no internet needed)
```

## Repository structure

```text
├── app/app.py                      # Streamlit dashboard
├── notebooks/
│   ├── 01_explore_eurostat.ipynb   # Live test of the EUROSTAT client
│   ├── 02_validation.ipynb         # Completeness, coverage, survey years, confidentiality, consistency checks
│   └── 03_analysis.ipynb           # HRI1 trends, substance groups, countries, minor crops, pesticide use
├── outputs/figures/                # Charts used in this README
├── scripts/
│   └── 01_ingest_eurostat.py       # Ingestion pipeline
├── sql/01_schema.sql               # Database schema
├── tests/test_eurostat_client.py   # Unit tests for the JSON-stat parser
└── src/eurostat_client.py          # EUROSTAT API client and JSON-stat parser
```

## Data and caveats

| Dataset | Content |
|---|---|
| `aei_hri` | Harmonised Risk Indicator 1, 2011–2024 |
| `aei_fm_salpest09` | Pesticide sales (kg of active substance), 2011–2024 |
| `aei_pestuse` | Pesticide use by crop (kg of active substance), national surveys 2011–2024 |
| `apro_cpsh1` | Crop area and production, 2011 onwards |

- HRI1 is indexed to each country's **own** 2011–2013 level, so it compares trends, not absolute risk, between countries.
- The breakdown by group of substances is published only for the EU as a whole.
- About 24% of pesticide sales values are confidential; they are stored as missing, never as zero.
- Pesticide use comes from national surveys: each country picks its crops and years (mostly every 5 years), and there is
  no EU total. Use per hectare = kg of active substance / crop area of the same year (`apro_cpsh1`).
- Minor-crop thresholds (≥1% nationally, <1% in the EU) are an analytical choice, not the regulatory definition.
- Recent crop areas are often estimates (flag `e`) and may be revised.

---

*Independent portfolio project – not affiliated with EPPO or EUROSTAT. Data: EUROSTAT, reused under its open data policy.*