"""Client for the EUROSTAT Dissemination Statistics API (JSON-stat 2.0)."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any

import pandas as pd
import requests


BASE_URL = "https://ec.europa.eu/eurostat/api/dissemination/statistics/1.0/data"


@dataclass
class EurostatDataset:
    """Parsed EUROSTAT dataset with tidy observations and provenance metadata."""

    dataset_code: str
    title: str
    updated: str | None
    df: pd.DataFrame
    dimension_labels: dict[str, dict[str, str]]
    status_labels: dict[str, str]

def fetch_jsonstat(
    dataset_code: str,
    params: dict[str, Any] | None = None,
    timeout: int = 60,
) -> dict[str, Any]:
    """Fetch a raw JSON-stat 2.0 payload from the EUROSTAT Statistics API."""
    query: dict[str, Any] = {"format": "JSON", "lang": "EN"}
    if params:
        query.update(params)

    url = f"{BASE_URL}/{dataset_code}"
    resp = requests.get(url, params=query, timeout=timeout)
    resp.raise_for_status()
    return resp.json()

def _decode_index(flat_idx: int, dim_codes: list[list[str]]) -> list[str]:
    """Convert a 1D JSON-stat flat index into one code per dimension."""
    coords = [""] * len(dim_codes)
    rem = flat_idx
    for i in range(len(dim_codes) - 1, -1, -1):
        rem, pos = divmod(rem, len(dim_codes[i]))
        coords[i] = dim_codes[i][pos]
    return coords


def parse_jsonstat(dataset_code: str, payload: dict[str, Any]) -> EurostatDataset:
    """Parse a JSON-stat 2.0 payload into a tidy EurostatDataset."""
    dim_ids: list[str] = payload["id"]
    dimensions: dict[str, Any] = payload["dimension"]

    dim_codes: list[list[str]] = []
    dimension_labels: dict[str, dict[str, str]] = {}

    for dim in dim_ids:
        cat = dimensions[dim]["category"]
        index = cat["index"]
        if isinstance(index, dict):
            codes = [code for code, _ in sorted(index.items(), key=lambda x: x[1])]
        else:
            codes = list(index)
        dim_codes.append(codes)
        dimension_labels[dim] = dict(cat.get("label", {}))

    raw_values = payload.get("value", {})
    if isinstance(raw_values, list):
        values = {str(i): v for i, v in enumerate(raw_values) if v is not None}
    else:
        values = raw_values

    statuses: dict[str, str] = payload.get("status", {})
    all_indices = sorted({int(k) for k in values} | {int(k) for k in statuses})

    rows: list[dict[str, Any]] = []
    for idx in all_indices:
        key = str(idx)
        codes = _decode_index(idx, dim_codes)
        row: dict[str, Any] = dict(zip(dim_ids, codes))
        row["value"] = values.get(key)
        row["status_flag"] = statuses.get(key)
        rows.append(row)

    df = pd.DataFrame(rows, columns=[*dim_ids, "value", "status_flag"])
    df["value"] = pd.to_numeric(df["value"], errors="coerce")

    status_labels = dict(
        payload.get("extension", {}).get("status", {}).get("label", {})
    )

    return EurostatDataset(
        dataset_code=dataset_code,
        title=payload.get("label", dataset_code),
        updated=payload.get("updated"),
        df=df,
        dimension_labels=dimension_labels,
        status_labels=status_labels,
    )


def fetch_dataset(
    dataset_code: str,
    params: dict[str, Any] | None = None,
    timeout: int = 60,
) -> EurostatDataset:
    """Fetch and parse a EUROSTAT dataset in one call."""
    payload = fetch_jsonstat(dataset_code, params=params, timeout=timeout)
    return parse_jsonstat(dataset_code, payload)