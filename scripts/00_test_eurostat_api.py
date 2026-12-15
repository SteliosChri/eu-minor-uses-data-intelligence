"""Smoke test for live EUROSTAT Dissemination Statistics API (JSON-stat 2.0).

Verifies connectivity, inspects dataset metadata (dimensions, latest available
years, observation counts, and EUROSTAT status flags such as 'c' confidential)
for the three core EPPO/MUCF datasets:
  - apro_cpsh1       (Crop production in EU standard humidity)
  - aei_fm_salpest09 (Pesticide sales by active-substance category)
  - aei_hri          (Harmonised Risk Indicator 1 for pesticides)
"""

from __future__ import annotations

import sys
from typing import Any

import requests

BASE_URL = "https://ec.europa.eu/eurostat/api/dissemination/statistics/1.0/data"

DATASETS: list[tuple[str, dict[str, str]]] = [
    ("apro_cpsh1", {"format": "JSON", "lang": "EN", "geo": "EL", "sinceTimePeriod": "2020"}),
    ("aei_fm_salpest09", {"format": "JSON", "lang": "EN", "geo": "EL", "sinceTimePeriod": "2018"}),
    ("aei_hri", {"format": "JSON", "lang": "EN", "geo": "EL", "sinceTimePeriod": "2018"}),
]


def inspect_dataset(code: str, params: dict[str, str]) -> bool:
    url = f"{BASE_URL}/{code}"
    print("=" * 72)
    print(f"Dataset: {code}")
    try:
        resp = requests.get(url, params=params, timeout=30)
        resp.raise_for_status()
        payload: dict[str, Any] = resp.json()
    except requests.RequestException as exc:
        print(f"  [ERROR] Request failed: {exc}")
        return False

    label = payload.get("label", "N/A")
    updated = payload.get("updated", "N/A")
    dim_ids = payload.get("id", [])
    dim_sizes = payload.get("size", [])
    values = payload.get("value", {})
    statuses = payload.get("status", {})

    print(f"  HTTP Status : {resp.status_code}")
    print(f"  Title       : {label}")
    print(f"  Last Updated: {updated}")
    print(f"  Dimensions  : {dict(zip(dim_ids, dim_sizes))}")
    print(f"  Non-null obs: {len(values)} | Flagged obs: {len(statuses)}")

    dims = payload.get("dimension", {})
    for dim_name in dim_ids:
        cat = dims.get(dim_name, {}).get("category", {})
        labels = cat.get("label", {})
        sample_items = list(labels.items())[:5]
        if dim_name == "time":
            print(f"  Years found : {list(labels.keys())}")
        else:
            print(f"  Sample {dim_name:<10}: {sample_items}")

    if statuses:
        flag_counts: dict[str, int] = {}
        for flag in statuses.values():
            flag_counts[flag] = flag_counts.get(flag, 0) + 1
        print(f"  Status flags: {flag_counts}")

    return True


def main() -> int:
    all_ok = True
    for code, params in DATASETS:
        ok = inspect_dataset(code, params)
        all_ok = all_ok and ok
    print("=" * 72)
    print("RESULT:", "ALL ENDPOINTS REACHABLE" if all_ok else "ONE OR MORE ENDPOINTS FAILED")
    return 0 if all_ok else 1


if __name__ == "__main__":
    sys.exit(main())
