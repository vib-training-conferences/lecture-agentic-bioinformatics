"""Known issue in the pinned protein-interactions skill (exercise 3).

data/synthetic/plip_synthetic_report.xml is a real PLIP 3.0.1 report, produced
from the synthetic file data/synthetic/synthetic_ligand_complex.pdb with
    plip -f data/synthetic/synthetic_ligand_complex.pdb -x
It contains three <bindingsite> elements; binding site 1 has one hydrogen bond
(receptor A:LYS1, ligand B:LIG1, donor-acceptor distance 3.65 Å).

At the pinned commit, plip_parser.parse_plip_xml() looks for <interactions>
only directly under the root, so it returns 0 records for PLIP 3.x reports.
The test is therefore marked xfail(strict=True):

* before the fix it is reported as "xfailed" (expected);
* after the fix (exercise 3, or instructor/patches/0001-*.patch) it passes,
  strict mode turns that into a failure, and you must remove the marker.
"""

from __future__ import annotations

import sys

import pytest

from conftest import SKILLS, SYNTHETIC

sys.path.insert(0, str(SKILLS / "protein-interactions" / "scripts"))
from plip_parser import parse_plip_xml  # noqa: E402

REPORT = SYNTHETIC / "plip_synthetic_report.xml"


def test_report_is_plip3_with_nested_bindingsites():
    text = REPORT.read_text(encoding="utf-8")
    assert "<plipversion>3.0.1</plipversion>" in text
    assert text.count("<bindingsite ") == 3


@pytest.mark.xfail(strict=True, reason="pinned parser ignores <bindingsite>/<interactions>; "
                                       "see exercises/exercise_03.md")
def test_parser_reads_plip3_report():
    report = parse_plip_xml(REPORT)
    assert report["summary"]["total"] == 1
    (record,) = report["interactions"]
    assert record["type"] == "hydrogen_bonds"
    assert record["receptor"]["restype"] == "LYS"
    assert record["receptor"]["reschain"] == "A"
    assert record["receptor"]["resnr"] == "1"
    assert float(record["distance"]) == pytest.approx(3.65)
