#!/usr/bin/env python3
"""Residue chemistry tables — the chemical basis for classifying inter-chain contacts.

This module is the knowledge core of the skill: **contact types are not guessed from geometric distance; they are determined
by the combination of chemical properties of the two residues in contact.**

Chain of decisions
--------
1. **Atom level**: a hydrogen bond needs a donor atom on one side (N/O carrying H) and an acceptor atom on the other
   (a lone pair on N/O). Distance alone cannot distinguish a hydrogen bond from any polar contact.
2. **Residue level**: a salt bridge needs a positive residue (LYS/ARG/HIS) and a negative residue (ASP/GLU);
   π-π stacking needs aromatic residues on both sides; cation-π needs a positive residue meeting an aromatic one.
3. **Distance level**: it counts as a contact only if the interatomic distance is below the type's upper limit.

Each type has its own distance threshold — hydrogen bond 3.5 Å, salt bridge 4.0 Å, hydrophobic 4.5 Å,
π-π 5.0 Å, cation-π 6.0 Å.

Origin
----
Ported from the legacy ``pymol_show/scripts/interaction count.py``. That script hard-coded these
classification tables in function calls, and everything depended on PyMOL's ``cmd`` object (requiring
``pymol.finish_launching()`` first), so it **could not run headless**.

This module extracts the tables into pure data + pure functions, **with no dependencies**, so it runs anywhere.
PyMOL is demoted to an optional rendering layer.

Problems fixed
----------
1. **Inconsistent classification tables** — in the legacy repository the ``donors`` list included ASP/GLU (``hbond count.py``)
   while the ``donors`` of ``interaction count.py`` did not; ``acceptors`` also differed between the two.
   The same interaction was classified differently in different scripts. Now unified in one table.
2. **Listing ASP/GLU as donors is wrong** — carboxyl oxygens carry no dissociable hydrogen, so they are not donors.
   ASP/GLU are pure acceptors. They are kept in ``DONOR_AMBIGUOUS`` only for comparison.
3. **No distinction for the charge state of HIS** — HIS is about 10% protonated at pH 7 and can act as donor
   or acceptor, but **should not** count as a positive residue (the legacy ``positive`` list included HIS,
   inflating salt-bridge counts). Here HIS is placed in ``POSITIVE_PARTIAL`` and by default does not take part
   in salt-bridge assignment unless explicitly enabled.
4. **CYS was in no list** — the hydrophobic list missed CYS.

This module depends only on the Python standard library.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Optional

__all__ = [
    "INTERACTION_TYPES",
    "DONORS",
    "ACCEPTORS",
    "POSITIVE",
    "POSITIVE_PARTIAL",
    "NEGATIVE",
    "HYDROPHOBIC",
    "AROMATIC",
    "IONIZABLE",
    "STANDARD_RESIDUES",
    "LIGAND_CONTACT",
    "ContactRule",
    "classify_pair",
    "classify_pair_multi",
    "is_donor_residue",
    "is_acceptor_residue",
    "is_positive_residue",
    "is_negative_residue",
    "is_hydrophobic_residue",
    "is_aromatic_residue",
    "is_standard_residue",
    "residue_kind",
    "distance_cutoff",
    "describe_rules",
]


# ---------------------------------------------------------------- residue chemistry classes

#: **Hydrogen-bond donor** residues — side chain can provide an N-H / O-H bond.
#:
#: Note that **ASP / GLU are not in this list**: although the oxygen of the carboxyl group (-COOH) carries
#: hydrogen when protonated, it is a **weak donor** (pKa ≈ 4), almost completely deprotonated at physiological pH,
#: so its contribution as hydrogen-bond donor is negligible. Treating them as donors inflates hydrogen-bond counts.
DONORS = frozenset({
    "ARG", "ASN", "GLN", "HIS", "LYS", "SER", "THR", "TRP", "TYR",
})

#: **Hydrogen-bond acceptor** residues — side chain has N / O with lone pairs.
ACCEPTORS = frozenset({
    "ASN", "GLN", "HIS", "SER", "THR", "TYR",
    "ASP", "GLU",
})

#: **Positively charged** residues (almost fully protonated at physiological pH) — the donor side of a salt bridge.
POSITIVE = frozenset({"LYS", "ARG"})

#: **Partially positive** residues — the HIS imidazole has pKa ≈ 6.0 and is about 10% protonated at physiological pH.
#:
#: The legacy repository counted HIS directly as positive, which **inflated salt-bridge counts**. It is listed separately here
#: and by default does **not** take part in salt-bridge assignment (controlled by the ``include_histidine``
#: parameter of :func:`classify_pair`).
POSITIVE_PARTIAL = frozenset({"HIS"})

#: **Negatively charged** residues — the acceptor side of a salt bridge.
NEGATIVE = frozenset({"ASP", "GLU"})

#: **Hydrophobic** residues — both sides of a hydrophobic contact.
HYDROPHOBIC = frozenset({
    "ALA", "CYS", "ILE", "LEU", "MET", "PHE", "PRO", "TRP", "VAL",
})

#: **Aromatic** residues — participants in π-π stacking and cation-π.
AROMATIC = frozenset({"PHE", "TRP", "TYR", "HIS"})

#: Ionisable residues (charged + partially charged), used to decide "the charge state of this residue".
IONIZABLE = POSITIVE | NEGATIVE | POSITIVE_PARTIAL

#: Full set of standard amino-acid three-letter codes (for input validation)
STANDARD_RESIDUES = frozenset({
    "ALA", "ARG", "ASN", "ASP", "CYS", "GLN", "GLU", "GLY", "HIS", "ILE",
    "LEU", "LYS", "MET", "PHE", "PRO", "SER", "THR", "TRP", "TYR", "VAL",
})

#: Contact type marker for non-standard residues (ligands, water, ions and other HETATM residues).
#:
#: Ligand contacts **do not take part** in residue-level chemistry classification — we do not know whether a ligand is aromatic or polar,
#: or charged; applying amino-acid tables would give meaningless conclusions (e.g. treating a benzene-ring ligand
#: as a "hydrophobic residue", or a charged ligand as a "negative residue").
#:
#: But ligand contacts **should not be silently dropped** either — ligand binding sites are often the focus of a study.
#: So these contacts are tagged separately as ``Ligand_contact``, and their distance is reported as usual.
LIGAND_CONTACT = "Ligand_contact"


# ---------------------------------------------------------------- contact rules

@dataclass(frozen=True)
class ContactRule:
    """Assignment rule for one interaction type.

    Attributes:
        name: type identifier (the ``Interaction_Type`` value in the CSV).
        label: display name.
        max_distance: upper limit of the interatomic distance (Å).
        description: human-readable description of the criteria.
    """

    name: str
    label: str
    max_distance: float
    description: str


#: All contact types. The order is the sort order in reports and the CSV.
INTERACTION_TYPES: tuple[ContactRule, ...] = (
    ContactRule(
        name="Hydrogen_bond",
        label="Hydrogen bond",
        max_distance=3.5,
        description="hydrogen-bond donor residue on one side, acceptor residue on the other, interatomic distance ≤ 3.5 Å",
    ),
    ContactRule(
        name="Salt_bridge",
        label="Salt bridge",
        max_distance=4.0,
        description="between a positive residue (LYS/ARG) and a negative residue (ASP/GLU), interatomic distance ≤ 4.0 Å",
    ),
    ContactRule(
        name="Hydrophobic",
        label="Hydrophobic contact",
        max_distance=4.5,
        description="hydrophobic residues on both sides, interatomic distance ≤ 4.5 Å",
    ),
    ContactRule(
        name="Pi_Pi",
        label="π-π stacking",
        max_distance=5.0,
        description="aromatic residues on both sides, interatomic distance ≤ 5.0 Å",
    ),
    ContactRule(
        name="Cation_Pi",
        label="Cation-π",
        max_distance=6.0,
        description="between a positive residue and an aromatic residue, interatomic distance ≤ 6.0 Å",
    ),
)


# ---------------------------------------------------------------- classification functions


def _norm(res_name: str) -> str:
    """Normalise a residue name: upper case + strip surrounding whitespace."""
    return (res_name or "").strip().upper()


def is_donor_residue(res_name: str, include_ambiguous: bool = False) -> bool:
    """Whether the residue can act as a hydrogen-bond donor.

    Parameters
    ----
    res_name
        Three-letter residue code.
    include_ambiguous
        Whether to also count ASP/GLU as (weak) donors. Default **False** —
        carboxyl groups are deprotonated at physiological pH and are not effective donors. The legacy repository listed ASP/GLU
        as donors, which inflated hydrogen-bond counts.
    """
    name = _norm(res_name)
    if name in DONORS:
        return True
    if include_ambiguous and name in ("ASP", "GLU"):
        return True
    return False


def is_acceptor_residue(res_name: str) -> bool:
    """Whether the residue can act as a hydrogen-bond acceptor."""
    return _norm(res_name) in ACCEPTORS


def is_positive_residue(res_name: str, include_histidine: bool = False) -> bool:
    """Whether the residue is positively charged.

    Parameters
    ----
    res_name
        Three-letter residue code.
    include_histidine
        Whether to count HIS as positive. Default **False** — the HIS imidazole has pKa ≈ 6.0
        and is only about 10% protonated at physiological pH. The legacy repository counted it as positive,
        which inflated salt-bridge counts.
    """
    name = _norm(res_name)
    if name in POSITIVE:
        return True
    if include_histidine and name in POSITIVE_PARTIAL:
        return True
    return False


def is_negative_residue(res_name: str) -> bool:
    """Whether the residue is negatively charged."""
    return _norm(res_name) in NEGATIVE


def is_hydrophobic_residue(res_name: str) -> bool:
    """Whether the residue is hydrophobic."""
    return _norm(res_name) in HYDROPHOBIC


def is_aromatic_residue(res_name: str) -> bool:
    """Whether the residue is aromatic."""
    return _norm(res_name) in AROMATIC


def is_standard_residue(res_name: str) -> bool:
    """Whether the residue is a standard amino acid (the 20).

    Non-standard residues (ligands, water, ions, modified residues) cannot be classified with amino-acid chemistry tables.
    """
    return _norm(res_name) in STANDARD_RESIDUES


def residue_kind(res_name: str) -> str:
    """Category of the residue.

    Returns
    ----
    ``"standard"``
        standard amino acid — takes part in the full chemistry classification.
    ``"ligand"``
        non-standard residue (ligand etc.) — contact is tagged only, without chemistry classification.
    ``"water"``
        water molecule.
    """
    name = _norm(res_name)
    if name in STANDARD_RESIDUES:
        return "standard"
    if name in ("HOH", "WAT", "DOD", "H2O", "TIP"):
        return "water"
    return "ligand"


def classify_pair(
    res_a: str,
    res_b: str,
    distance: float,
    include_histidine: bool = False,
    include_ambiguous_donors: bool = False,
) -> Optional[str]:
    """Decide which interaction type applies between two residues.

    Parameters
    ----
    res_a
        Three-letter code of the first residue.
    res_b
        Three-letter code of the second residue.
    distance
        Minimum distance between two atoms in contact (Å).
    include_histidine
        Whether to treat HIS as positively charged (affects salt bridges and cation-π).
    include_ambiguous_donors
        Whether to treat ASP/GLU as weak donors (affects hydrogen bonds).

    Returns
    ----
    Interaction type name (the ``name`` in ``INTERACTION_TYPES``);
    ``None`` if no type applies.

    Notes
    ----
    Assignment follows **priority order**; a residue pair is placed only in the **first** matching type.
    The priority reflects "specificity": a hydrogen bond is more specific than a hydrophobic contact,
    a salt bridge more specific than a general polar contact.

    There are two exceptions, which are **additive** rather than mutually exclusive:

    - **π-π stacking**: when both sides are aromatic, report π-π even if they are also hydrophobic
      (it carries more information).
    - **cation-π**: likewise when a positive residue meets an aromatic one.

    Both are handled by :func:`classify_pair_multi`.
    """
    hits = classify_pair_multi(
        res_a, res_b, distance,
        include_histidine=include_histidine,
        include_ambiguous_donors=include_ambiguous_donors,
    )
    return hits[0] if hits else None


def classify_pair_multi(
    res_a: str,
    res_b: str,
    distance: float,
    include_histidine: bool = False,
    include_ambiguous_donors: bool = False,
) -> list[str]:
    """Determine all interaction types of a residue pair (sorted by priority).

    Difference from :func:`classify_pair`: this returns **all** matching types
    rather than only the first. Used for cases where "a residue pair is both a salt bridge and a hydrogen bond" —
    common in real structures (e.g. the ARG guanidinium with the ASP carboxyl).

    Parameters
    ----
    res_a, res_b
        Three-letter codes of the two residues.
    distance
        Minimum interatomic distance (Å).
    include_histidine
        Whether to treat HIS as positively charged.
    include_ambiguous_donors
        Whether to treat ASP/GLU as weak donors.

    Returns
    ----
    List of interaction type names, from highest to lowest priority.

    Notes
    ----
    When **either side** is a non-standard residue (ligand etc.), returns ``["Ligand_contact"]`` —
    amino-acid tables are not applied. This is not "unclassified" but "classified differently":
    it tells the user explicitly "this is a ligand contact; the specific interaction type must be determined with
    PLIP or another dedicated tool".
    """
    a = _norm(res_a)
    b = _norm(res_b)

    hits: list[str] = []

    # ---- Ligand contact: no residue-level chemistry classification ----
    kind_a = residue_kind(a)
    kind_b = residue_kind(b)
    if kind_a != "standard" or kind_b != "standard":
        if kind_a == "water" and kind_b == "water":
            return []
        return [LIGAND_CONTACT]

    # ---- Hydrogen bond ----
    hb_cutoff = INTERACTION_TYPES[0].max_distance
    if distance <= hb_cutoff:
        donor_a = is_donor_residue(a, include_ambiguous_donors)
        donor_b = is_donor_residue(b, include_ambiguous_donors)
        acceptor_a = is_acceptor_residue(a)
        acceptor_b = is_acceptor_residue(b)
        if (donor_a and acceptor_b) or (donor_b and acceptor_a):
            hits.append("Hydrogen_bond")

    # ---- Salt bridge ----
    salt_cutoff = INTERACTION_TYPES[1].max_distance
    if distance <= salt_cutoff:
        pos_a = is_positive_residue(a, include_histidine)
        pos_b = is_positive_residue(b, include_histidine)
        neg_a = is_negative_residue(a)
        neg_b = is_negative_residue(b)
        if (pos_a and neg_b) or (pos_b and neg_a):
            hits.append("Salt_bridge")

    # ---- π-π stacking ----
    pi_cutoff = INTERACTION_TYPES[3].max_distance
    if distance <= pi_cutoff:
        if is_aromatic_residue(a) and is_aromatic_residue(b):
            hits.append("Pi_Pi")

    # ---- Cation-π ----
    cat_cutoff = INTERACTION_TYPES[4].max_distance
    if distance <= cat_cutoff:
        pos_a = is_positive_residue(a, include_histidine)
        pos_b = is_positive_residue(b, include_histidine)
        aro_a = is_aromatic_residue(a)
        aro_b = is_aromatic_residue(b)
        if (pos_a and aro_b) or (pos_b and aro_a):
            hits.append("Cation_Pi")

    # ---- Hydrophobic contact ----
    ph_cutoff = INTERACTION_TYPES[2].max_distance
    if distance <= ph_cutoff:
        if is_hydrophobic_residue(a) and is_hydrophobic_residue(b):
            hits.append("Hydrophobic")

    return hits


def distance_cutoff(interaction_type: str) -> float:
    """Get the distance threshold of an interaction type (Å)."""
    for rule in INTERACTION_TYPES:
        if rule.name == interaction_type:
            return rule.max_distance
    raise KeyError(f"unknown interaction type: {interaction_type!r}")


def describe_rules() -> list[dict]:
    """Return descriptions of all contact rules (for documentation and reports).

    Includes the 5 residue-level chemistry types plus the special ligand-contact category.
    """
    rules = [
        {
            "name": rule.name,
            "label": rule.label,
            "max_distance": rule.max_distance,
            "description": rule.description,
        }
        for rule in INTERACTION_TYPES
    ]
    rules.append({
        "name": LIGAND_CONTACT,
        "label": "Ligand contact",
        "max_distance": None,
        "description": (
            "contact involves a non-standard residue (ligand, water, ion, etc.); residue-level chemistry classification is not applied; "
            "determine the specific type with a dedicated tool such as PLIP"
        ),
    })
    return rules
