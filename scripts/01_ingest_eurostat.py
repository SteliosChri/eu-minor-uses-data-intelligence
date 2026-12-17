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


def fetch_by_country(code):
    """Fetch a dataset one country at a time (avoids the API size limit) and combine."""
    parts = [fetch_dataset(code, {"geo": geo, "sinceTimePeriod": SINCE_YEAR}) for geo in GEOS]

    ds = parts[-1]
    ds["df"] = pd.concat([p["df"] for p in parts], ignore_index=True)
    for p in parts:
        for dim, labels in p["labels"].items():
            ds["labels"].setdefault(dim, {}).update(labels)
    return ds


def load_facts(con, table, df, dims):
    """Replace the content of a fact table with fresh rows."""
    facts = df.assign(year=df["time"].astype(int))[dims + ["year", "value", "status_flag"]]
    rows = facts.astype(object).where(facts.notna(), None).values.tolist()

    con.execute(f"DELETE FROM {table}")
    placeholders = ", ".join(["?"] * len(facts.columns))
    con.executemany(f"INSERT INTO {table} ({', '.join(facts.columns)}) VALUES ({placeholders})", rows)
    return len(rows)


def load_labels(con, code, ds):
    """Store the code -> label lookups of one dataset."""
    con.execute("DELETE FROM dimension_labels WHERE dataset_code = ?", (code,))
    rows = [(code, dim, c, label) for dim, labels in ds["labels"].items() for c, label in labels.items()]
    con.executemany("INSERT INTO dimension_labels VALUES (?, ?, ?, ?)", rows)
    con.executemany("INSERT OR REPLACE INTO status_labels VALUES (?, ?)", ds["status_labels"].items())


if __name__ == "__main__":
    con = sqlite3.connect(DB_PATH)
    con.executescript(SCHEMA_PATH.read_text(encoding="utf-8"))

    for code, config in DATASETS.items():
        print(f"Fetching {code} ...")
        ds = fetch_by_country(code)

        n_rows = load_facts(con, config["table"], ds["df"], config["dims"])
        load_labels(con, code, ds)

        # Audit log: which EUROSTAT version was loaded, when, and how many rows
        fetched_at = datetime.now().isoformat(timespec="seconds")
        con.execute(
            "INSERT OR REPLACE INTO datasets VALUES (?, ?, ?, ?, ?)",
            (code, ds["title"], ds["updated"], fetched_at, n_rows),
        )
        con.commit()
        print(f"  -> {config['table']}: {n_rows} rows")

    print("Done:", DB_PATH)
    con.close()
