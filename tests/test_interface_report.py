"""Tests for src/interface_report.py on the synthetic two-chain complex.

The synthetic interface (upstream quickstart) has 6 residue contacts:
A:LYS1-B:GLU1 salt bridge, A:PHE2-B:ALA2 hydrophobic, A:PHE2-B:PHE3 pi-pi,
and three distance-only contacts. Expected numbers below were derived by hand
from the contacts.csv the skill writes for that input.
"""

from __future__ import annotations

import hashlib

import pandas as pd
import pytest

from conftest import SYNTHETIC
from src.interface_report import (
    crosscheck_with_biopython,
    load_contacts,
    plot_hotspots,
    residue_hotspots,
)


@pytest.fixture(scope="module")
def table(contacts_dir) -> pd.DataFrame:
    return residue_hotspots(load_contacts(contacts_dir / "contacts.csv"))


def test_top_residue_is_phe2(table):
    top = table.iloc[0]
    assert top["residue"] == "A:PHE2"
    assert top["n_contacts"] == 3          # with B:GLU1, B:ALA2, B:PHE3
    assert top["n_typed"] == 2             # hydrophobic + pi-pi
    assert top["types"] == "Hydrophobic;Pi_Pi"


def test_every_contact_counted_twice(table, contacts_dir):
    n_pairs = len(load_contacts(contacts_dir / "contacts.csv"))
    assert table["n_contacts"].sum() == 2 * n_pairs  # one count per side


def test_order_is_deterministic(contacts_dir):
    a = residue_hotspots(load_contacts(contacts_dir / "contacts.csv"))
    b = residue_hotspots(load_contacts(contacts_dir / "contacts.csv"))
    pd.testing.assert_frame_equal(a, b)


def test_top_n(table, contacts_dir):
    assert len(residue_hotspots(load_contacts(contacts_dir / "contacts.csv"), top=2)) == 2


def test_rejects_wrong_csv(tmp_path):
    bad = tmp_path / "bad.csv"
    bad.write_text("a,b\n1,2\n", encoding="utf-8")
    with pytest.raises(ValueError, match="missing columns"):
        load_contacts(bad)


def test_figure_is_byte_stable(table, tmp_path):
    p1, p2 = tmp_path / "a.png", tmp_path / "b.png"
    plot_hotspots(table, p1)
    plot_hotspots(table, p2)
    assert hashlib.sha256(p1.read_bytes()).digest() == hashlib.sha256(p2.read_bytes()).digest()


def test_biopython_agrees_with_skill(structure_dir):
    result = crosscheck_with_biopython(SYNTHETIC / "alpha_helix.pdb",
                                       structure_dir / "structure_analysis.json")
    assert result["match"].all(), result.to_string()
    assert result.loc[0, "bio_residues"] == 8
    assert result.loc[0, "bio_atoms"] == 47


def test_multi_type_labels_are_split_and_deduplicated():
    """The skill writes All_Types as 'Hydrogen_bond; Salt_bridge' (with a space).

    Found on 1BRS: the unstripped split gave ' Salt_bridge' and duplicate labels.
    """
    row = dict(Chain_Pair="A-D", ChainA="A", ResnA="ARG", ResiA="83", ChainB="D",
               ResnB="ASP", ResiB="39", Min_Distance=2.5, N_Atom_Pairs=26,
               Interaction_Type="Hydrogen_bond", All_Types="Hydrogen_bond; Salt_bridge")
    other = dict(row, ResnB="TYR", ResiB="29", Min_Distance=2.7,
                 Interaction_Type="Hydrogen_bond", All_Types="Hydrogen_bond; Cation_Pi")
    result = residue_hotspots(pd.DataFrame([row, other]))
    arg = result[result["residue"] == "A:ARG83"].iloc[0]
    assert arg["types"] == "Cation_Pi;Hydrogen_bond;Salt_bridge"
