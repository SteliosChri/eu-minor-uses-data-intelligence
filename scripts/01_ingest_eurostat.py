"""Load EUROSTAT datasets (EU-27 + EU27_2020) into the local SQLite database."""

import sqlite3
import sys
from datetime import datetime
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from src.eurostat_client import fetch_dataset

DB_PATH = ROOT / "data" / "processed" / "mucf_eurostat.db"
SCHEMA_PATH = ROOT / "sql" / "01_schema.sql"

GEOS = [
    "EU27_2020",
    "AT", "BE", "BG", "CY", "CZ", "DE", "DK", "EE", "EL",
    "ES", "FI", "FR", "HR", "HU", "IE", "IT", "LT", "LU",
    "LV", "MT", "NL", "PL", "PT", "RO", "SE", "SI", "SK",
]

# dataset code -> target table and the dimensions we keep (freq is dropped)
DATASETS = {
    "aei_fm_salpest09": ("fact_pesticide_sales", ["pesticid", "unit", "geo"]),
    "apro_cpsh1":       ("fact_crop_production", ["crops", "strucpro", "geo"]),
    "aei_hri":          ("fact_hri",             ["subst_cat", "unit", "geo"]),
    "aei_pestuse":      ("fact_pesticide_use",   ["crops", "pesticid", "unit", "geo"]),
}

con = sqlite3.connect(DB_PATH)
con.executescript(SCHEMA_PATH.read_text(encoding="utf-8"))

for code, (table, dims) in DATASETS.items():
    print(f"Fetching {code} ...")
    # Pesticide use has no EU aggregate: the API refuses the request for EU27_2020
    geos = GEOS[1:] if code == "aei_pestuse" else GEOS
    # One request per country: a single request for all countries exceeds the API size limit
    parts = [fetch_dataset(code, {"geo": geo, "sinceTimePeriod": "2011"}) for geo in geos]
    df = pd.concat([p["df"] for p in parts], ignore_index=True)
    labels, flags = {}, {}
    for p in parts:
        flags.update(p["status_labels"])
        for dim, dim_labels in p["labels"].items():
            labels.setdefault(dim, {}).update(dim_labels)

    # Facts: replace the whole table, so running the script twice gives the same result
    facts = df.assign(year=df["time"].astype(int))[dims + ["year", "value", "status_flag"]]
    rows = facts.astype(object).where(facts.notna(), None).values.tolist()  # NaN -> NULL, never 0
    con.execute(f"DELETE FROM {table}")
    con.executemany(f"INSERT INTO {table} ({', '.join(facts.columns)}) VALUES ({', '.join('?' * len(facts.columns))})", rows)

    # Labels: code -> readable name, and the meaning of the status flags
    con.execute("DELETE FROM dimension_labels WHERE dataset_code = ?", (code,))
    con.executemany("INSERT INTO dimension_labels VALUES (?, ?, ?, ?)",
                    [(code, dim, c, label) for dim, dim_labels in labels.items() for c, label in dim_labels.items()])
    con.executemany("INSERT OR REPLACE INTO status_labels VALUES (?, ?)", flags.items())

    # Audit log: which EUROSTAT version was loaded, when, and how many rows
    con.execute("INSERT OR REPLACE INTO datasets VALUES (?, ?, ?, ?, ?)",
                (code, parts[-1]["title"], parts[-1]["updated"], datetime.now().isoformat(timespec="seconds"), len(rows)))
    con.commit()
    print(f"  -> {table}: {len(rows)} rows")

con.close()
print("Done:", DB_PATH)
