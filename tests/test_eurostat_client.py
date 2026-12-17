"""Tests for the EUROSTAT JSON-stat parser, using a tiny hand-made payload (no internet needed)."""
import math

from src.eurostat_client import parse_jsonstat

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


def test_cells_are_decoded_in_the_right_order():
    df = parse_jsonstat(PAYLOAD)["df"]
    assert df[["geo", "time"]].values.tolist() == [["AT", "2023"], ["AT", "2024"], ["EL", "2023"], ["EL", "2024"]]
    assert df["value"].tolist()[3] == 7.5


def test_parse_keeps_title_and_labels():
    ds = parse_jsonstat(PAYLOAD)
    assert ds["title"] == "Test dataset"
    assert ds["labels"]["geo"]["EL"] == "Greece"


def test_confidential_cell_is_missing_not_zero():
    ds = parse_jsonstat(PAYLOAD)
    row = ds["df"].iloc[2]
    assert math.isnan(row["value"])          # missing, never 0
    assert row["status_flag"] == "c"         # the reason is kept
    assert ds["status_labels"]["c"] == "confidential"
