# EU Minor Uses – Data Intelligence

[![tests](https://github.com/SteliosChri/eu-minor-uses-data-intelligence/actions/workflows/tests.yml/badge.svg)](https://github.com/SteliosChri/eu-minor-uses-data-intelligence/actions/workflows/tests.yml)

A reproducible data pipeline and interactive dashboard on **pesticide risk** and **minor crops** in the EU,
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

![HRI1 by group of active substances](outputs/figures/hri1_eu_groups.png)

## Interactive dashboard

A Streamlit app with a clickable EU map. Selecting a country updates every section:

| Tab | Content |
|---|---|
| Risk trend | HRI1 over time, key figures and distance to the Farm to Fork target |
| Substance groups | HRI1 by group of active substances (EU level, as published by EUROSTAT) |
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
│   ├── 02_validation.ipynb         # Completeness, coverage, confidentiality, consistency checks
│   └── 03_analysis.ipynb           # HRI1 trends, substance groups, countries, minor crops
├── outputs/figures/                # Charts used in this README
├── scripts/
│   ├── 00_test_eurostat_api.py     # API smoke test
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
| `apro_cpsh1` | Crop area and production, 2011 onwards |

- HRI1 is indexed to each country's **own** 2011–2013 level, so it compares trends, not absolute risk, between countries.
- The breakdown by group of substances is published only for the EU as a whole.
- About 24% of pesticide sales values are confidential; they are stored as missing, never as zero.
- Minor-crop thresholds (≥1% nationally, <1% in the EU) are an analytical choice, not the regulatory definition.
- Recent crop areas are often estimates (flag `e`) and may be revised.

---

*Independent portfolio project – not affiliated with EPPO or EUROSTAT. Data: EUROSTAT, reused under its open data policy.*