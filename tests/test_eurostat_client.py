"""Tests for the EUROSTAT JSON-stat parser, using a tiny hand-made payload (no internet needed)."""
import math

from src.eurostat_client import _decode_index, parse_jsonstat

# A miniature JSON-stat payload: 2 countries x 2 years = 4 cells.
# Cell 2 (EL, 2023) is confidential: it has a status flag but no value.
PAYLOAD = {
    "label": "Test dataset",
    "updated": "2026-12-16",
    "id": ["geo", "time"],
    "dimension": {
        "geo": {"category": {"index": {"AT": 0, "EL": 1}, "label": {"AT": "Austria", "EL": "Greece"}}},
        "time": {"category": {"index": {"2023": 0, "2024": 1}, "label": {"2023": "2023", "2024": "2024"}}},
    },
    "value": {"0": 10.0, "1": 12.0, "3": 7.5},
    "status": {"2": "c"},
    "extension": {"status": {"label": {"c": "confidential"}}},
}


def test_decode_index_last_dimension_changes_fastest():
    codes = [["AT", "EL"], ["2023", "2024"]]
    assert _decode_index(0, codes) == ["AT", "2023"]
    assert _decode_index(1, codes) == ["AT", "2024"]
    assert _decode_index(2, codes) == ["EL", "2023"]
    assert _decode_index(3, codes) == ["EL", "2024"]


def test_parse_keeps_every_cell_with_value_or_flag():
    ds = parse_jsonstat("test", PAYLOAD)
    assert len(ds.df) == 4
    assert ds.title == "Test dataset"
    assert ds.dimension_labels["geo"]["EL"] == "Greece"


def test_confidential_cell_is_missing_not_zero():
    ds = parse_jsonstat("test", PAYLOAD)
    row = ds.df[(ds.df["geo"] == "EL") & (ds.df["time"] == "2023")].iloc[0]
    assert math.isnan(row["value"])          # missing, never 0
    assert row["status_flag"] == "c"         # the reason is kept
    assert ds.status_labels["c"] == "confidential"