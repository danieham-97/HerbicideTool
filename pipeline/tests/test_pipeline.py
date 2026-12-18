import json
import subprocess
import sys
from pathlib import Path

import pytest

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
import build_data as bd  # noqa: E402


@pytest.fixture(scope="module")
def data(tmp_path_factory):
    out = tmp_path_factory.mktemp("out")
    assert bd.main(["--source", "fixtures", "--out", str(out)]) == 0
    return {p.stem: json.loads(p.read_text()) for p in out.glob("*.json")}


def test_only_herbicides(data):
    names = [p["name"] for p in data["products"]]
    assert not any("Fungicide" in n for n in names)
    assert len(names) == 6


def test_moa_matching_strips_salts(data):
    p = next(p for p in data["products"] if "Glyphosate" in p["name"])
    assert p["ais"][0]["name"] == "Glyphosate isopropylamine salt"
    assert p["moa"] == ["9"]


def test_premix_collects_all_groups(data):
    p = next(p for p in data["products"] if "Triple" in p["name"])
    assert p["moa"] == ["5", "15", "27"]
    assert p["rup"] is True
    assert sum(a["pct"] for a in p["ais"]) == pytest.approx(42.9)


def test_cancelled_status_and_dates(data):
    p = next(p for p in data["products"] if "Cancelled" in p["name"])
    assert p["status"] == "Cancelled" and p["canDate"] == "2023-12-15"
    assert data["meta"]["counts"]["active"] == 5


def test_reg_number_and_links(data):
    p = data["products"][0]
    assert p["pplsUrl"].startswith("https://ordspub.epa.gov/")
    assert p["pplsUrl"].endswith(p["reg"])


def test_sample_flag_and_no_unmatched(data):
    assert data["meta"]["sample"] is True
    assert data["meta"]["unmatchedMoa"] == []


def test_ingredient_counts(data):
    atrazine = next(i for i in data["ingredients"] if i["name"] == "Atrazine")
    assert atrazine["products"] == 1 and atrazine["moa"] == ["5"]


def test_missing_column_fails_loudly(tmp_path):
    for f in (bd.FIXTURES).iterdir():
        (tmp_path / f.name).write_text(f.read_text())
    (tmp_path / "PRODUCT.TXT").write_text("REG,NAME\n1-1,X\n")
    with pytest.raises(bd.ScopeError, match="missing column"):
        bd.build(tmp_path, tmp_path / "hrac_master.csv", True, [])


def test_live_thresholds_reject_tiny_result(tmp_path):
    bd.SCOPE.pop("allow_small", None)
    with pytest.raises(bd.ScopeError, match="expected >="):
        bd.build(bd.FIXTURES, bd.FIXTURES / "hrac_master.csv", False, [])


def test_norm_ai():
    assert bd.norm_ai("Dicamba, diglycolamine salt") == "dicamba"
    assert bd.norm_ai("2,4-D, 2-ethylhexyl ester") == "2,4-d"


def test_smart_title_keeps_codes():
    assert bd.smart_title("SAMPLE AUXIN 4SL HERBICIDE") == "Sample Auxin 4SL Herbicide"
    assert bd.smart_title("SAMPLE 2,4-D AMINE DF") == "Sample 2,4-D Amine DF"
    assert bd.smart_title("Already Mixed Case") == "Already Mixed Case"
