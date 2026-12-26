"""Checks on the steps around dbt: text repair, packing, and the exported files."""
import json
from pathlib import Path

import numpy as np
import pytest

from pipeline.export import YEARS, pack, unpack
from pipeline.text import repair

DASHBOARD = Path(__file__).resolve().parents[1] / "dashboard"


@pytest.fixture(scope="module")
def listings():
    return json.loads((DASHBOARD / "listings.json").read_text())


@pytest.mark.parametrize("correct", ["Père Lachaise", "39 m² Paris (Sacre Cœur)", "上環", "plain text"])
def test_repair_undoes_both_bad_conversions(correct):
    # Windows-1252 has no character for five byte values; those pass through as they are.
    garbled = "".join(
        chr(b) if b in (0x81, 0x8D, 0x8F, 0x90, 0x9D) else bytes([b]).decode("cp1252")
        for b in correct.encode("utf-8")
    )
    assert repair(garbled.encode("utf-8").decode("latin-1")) == correct


def test_repair_leaves_good_text_alone():
    assert repair("Café Zürich") == "Café Zürich"
    assert repair(None) == ""


def test_pack_and_unpack_are_opposites():
    values = np.array([0, 1, 63, 64, 4095])
    assert pack(values, 2) == "00010_10__"
    assert unpack(pack(values, 2), 2).tolist() == values.tolist()


def test_pack_refuses_values_that_do_not_fit():
    # The original script cut these down without warning.
    with pytest.raises(ValueError):
        pack([4096], 2)


def test_every_column_has_one_value_per_listing(listings):
    for name, text in listings["c"].items():
        assert len(text) == listings["n"] * listings["w"][name], name


def test_exported_reviews_add_up(listings):
    exported = sum(int(unpack(listings["c"][f"y{y}"], 2).sum()) for y in YEARS)
    assert exported == listings["meta"]["reviewsTotal"]
    assert sum(row[3] for row in listings["meta"]["cube"]) == exported
