"""Load EUROSTAT datasets (EU-27 + EU27_2020) into the local SQLite database."""

import sqlite3
from datetime import datetime
import sys
from pathlib import Path
import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from src.eurostat_client import fetch_dataset

DB_PATH = ROOT / "data" / "processed" / "mucf_eurostat.db"
SCHEMA_PATH = ROOT / "sql" / "01_schema.sql"

SINCE_YEAR = "2011"

GEOS = [
    "EU27_2020",
    "AT", "BE", "BG", "CY", "CZ", "DE", "DK", "EE", "EL",
    "ES", "FI", "FR", "HR", "HU", "IE", "IT", "LT", "LU",
    "LV", "MT", "NL", "PL", "PT", "RO", "SE", "SI", "SK",
]

# dataset code -> target table and the dimensions we keep (freq is dropped)
DATASETS = {
    "aei_fm_salpest09": {"table": "fact_pesticide_sales", "dims": ["pesticid", "unit", "geo"]},
    "apro_cpsh1":       {"table": "fact_crop_production", "dims": ["crops", "strucpro", "geo"]},
    "aei_hri":          {"table": "fact_hri",             "dims": ["subst_cat", "unit", "geo"]},
}

def to_fact_rows(ds, dims):
    """Keep only the columns of the fact table and turn 'time' into an integer year."""
    df = ds.df.copy()
    df["year"] = df["time"].astype(int)
    return df[dims + ["year", "value", "status_flag"]]

def fetch_by_country(code):
    """Fetch a dataset one country at a time (avoids the API size limit) and combine."""
    frames = []
    labels = {}

    for geo in GEOS:
        ds = fetch_dataset(code, {"geo": geo, "sinceTimePeriod": SINCE_YEAR})
        frames.append(ds.df)
        for dim, dim_labels in ds.dimension_labels.items():
            labels.setdefault(dim, {}).update(dim_labels)

    ds.df = pd.concat(frames, ignore_index=True)
    ds.dimension_labels = labels
    return ds

def load_facts(con, table, facts):
    """Replace the content of a fact table with fresh rows."""
    con.execute(f"DELETE FROM {table}")

    rows = facts.astype(object).where(facts.notna(), None).values.tolist()
    columns = ", ".join(facts.columns)
    placeholders = ", ".join(["?"] * len(facts.columns))

    con.executemany(f"INSERT INTO {table} ({columns}) VALUES ({placeholders})", rows)

def load_labels(con, ds):
    """Store the code -> label lookups of one dataset."""
    con.execute("DELETE FROM dimension_labels WHERE dataset_code = ?", (ds.dataset_code,))

    rows = []
    for dim, labels in ds.dimension_labels.items():
        for code, label in labels.items():
            rows.append((ds.dataset_code, dim, code, label))
    con.executemany("INSERT INTO dimension_labels VALUES (?, ?, ?, ?)", rows)

    con.executemany("INSERT OR REPLACE INTO status_labels VALUES (?, ?)", ds.status_labels.items())

def log_dataset(con, ds, n_rows):
    """Record which EUROSTAT version was loaded, when, and how many rows."""
    fetched_at = datetime.now().isoformat(timespec="seconds")
    con.execute(
        "INSERT OR REPLACE INTO datasets VALUES (?, ?, ?, ?, ?)",
        (ds.dataset_code, ds.title, ds.updated, fetched_at, n_rows),
    )

if __name__ == "__main__":
    con = sqlite3.connect(DB_PATH)
    con.executescript(SCHEMA_PATH.read_text(encoding="utf-8"))

    for code, config in DATASETS.items():
        print(f"Fetching {code} ...")
        ds = fetch_by_country(code)
        facts = to_fact_rows(ds, config["dims"])

        load_facts(con, config["table"], facts)
        load_labels(con, ds)
        log_dataset(con, ds, len(facts))
        con.commit()

        print(f"  -> {config['table']}: {len(facts)} rows")

    print("Done:", DB_PATH)
    con.close()