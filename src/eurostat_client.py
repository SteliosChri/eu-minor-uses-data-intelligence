"""Download EUROSTAT datasets (JSON-stat format) and turn them into tidy tables."""

import pandas as pd
import requests

BASE_URL = "https://ec.europa.eu/eurostat/api/dissemination/statistics/1.0/data"


def fetch_dataset(code, params=None):
    """Download one EUROSTAT dataset and return it parsed."""
    query = {"format": "JSON", "lang": "EN", **(params or {})}
    response = requests.get(f"{BASE_URL}/{code}", params=query, timeout=60)
    response.raise_for_status()
    return parse_jsonstat(response.json())


def parse_jsonstat(payload):
    """Turn a JSON-stat payload into a dict: a tidy table plus its labels.

    Kept separate from fetch_dataset so the tests can run on a small payload without internet.
    """
    dims = payload["id"]
    categories = [payload["dimension"][d]["category"] for d in dims]
    dim_codes = [sorted(c["index"], key=c["index"].get) for c in categories]
    values = payload.get("value", {})
    statuses = payload.get("status", {})

    # Keep every cell that has a value OR a flag: confidential cells have only a flag
    rows = []
    for cell in sorted({int(k) for k in values} | {int(k) for k in statuses}):
        # The cell number encodes one position per dimension; the last dimension changes fastest
        row, rest = {}, cell
        for dim, codes in reversed(list(zip(dims, dim_codes))):
            rest, position = divmod(rest, len(codes))
            row[dim] = codes[position]
        row["value"] = values.get(str(cell))
        row["status_flag"] = statuses.get(str(cell))
        rows.append(row)

    df = pd.DataFrame(rows, columns=dims + ["value", "status_flag"])
    df["value"] = pd.to_numeric(df["value"])

    return {
        "title": payload.get("label"),
        "updated": payload.get("updated"),
        "df": df,
        "labels": {d: c.get("label", {}) for d, c in zip(dims, categories)},
        "status_labels": payload.get("extension", {}).get("status", {}).get("label", {}),
    }
