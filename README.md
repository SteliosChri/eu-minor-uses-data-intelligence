# EU Minor Uses Data Intelligence

> Reproducible agronomic & plant-protection data pipeline analyzing **EUROSTAT** crop production (`apro_cpsh1`), pesticide sales (`aei_fm_salpest09`), and Harmonised Risk Indicator 1 (`aei_hri`) to support European Minor Uses coordination (**EPPO / MUCF**).

## Project Status
- [x] Phase 1.1 — Repository scaffold & live EUROSTAT API verification
- [ ] Phase 1.2 — Automated ingestion, cleaning & SQL database build
- [ ] Phase 1.3 — Data quality audit (`c` confidential, `< 500 ha` censoring) & EPPO crop crosswalk
- [ ] Phase 1.4 — Statistical trend analysis, EU country clustering & Python/R (`ggplot2`) visualizations
- [ ] Phase 1.5 — Interactive Streamlit app, Tableau Public dataset & 2-page Executive Analytical Note

## Repository Structure
```text
eu-minor-uses-data-intelligence/
├── app/              # Interactive Streamlit dashboard
├── data/
│   ├── raw/          # Raw EUROSTAT API payloads (gitignored)
│   ├── processed/    # Cleaned datasets & SQLite database (gitignored)
│   ├── reference/    # EUROSTAT -> EPPO crop crosswalk & lookup tables
│   └── tableau/      # Clean flat CSV exports for Tableau Public
├── notebooks/        # Exploratory analysis notebooks
├── outputs/
│   ├── figures/      # Publication-grade Python & R (ggplot2) figures
│   └── reports/      # 2-page Executive Analytical Note (Markdown & PDF)
├── r_analysis/       # R / ggplot2 visualization & statistical scripts
├── scripts/          # Reproducible numbered pipeline scripts
├── sql/              # SQLite / PostgreSQL-ready schema & analytical queries
└── src/              # Reusable Python modules (EUROSTAT client, transforms)
```
