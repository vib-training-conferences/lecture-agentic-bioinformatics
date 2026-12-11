#!/usr/bin/env python3
"""UniProt metadata client (built on the shared ``http_session``).

Makes network requests only when called explicitly; degrades gracefully to ``None`` if ``requests`` is missing.

Interface:

- :func:`fetch_uniprot_entry` — fetch a single UniProtKB entry by accession
- :func:`search_uniprot` — batch search (``accession:X OR accession:Y``)
- :func:`parse_uniprot_entry` — flatten UniProt JSON into a table row

Usage:
    from uniprot_client import fetch_uniprot_entries
    rows = fetch_uniprot_entries(["P69905"], session=None)
"""

from __future__ import annotations

import sys
from collections.abc import Sequence
from pathlib import Path
from typing import Any, Optional

sys.path.insert(0, str(Path(__file__).resolve().parents[3] / "packages"))

from bioagent_core import get_logger, http_session  # noqa: E402

__all__ = ["fetch_uniprot_entries", "parse_uniprot_entry", "UNIPROT_BASE_URL"]

UNIPROT_BASE_URL = "https://rest.uniprot.org"

LOGGER = get_logger("bioagent.protein-structure")

# Fields to request from UniProt
QUERY_FIELDS = (
    "accession",
    "id",
    "protein_name",
    "gene_names",
    "organism_name",
    "organism_id",
    "length",
    "mass",
    "entry_type",
    "reviewed",
)


def parse_uniprot_entry(entry: dict) -> dict:
    """Flatten a UniProtKB JSON entry into one table row.

    Extracted fields: accession, entry_name, entry_type, protein_name, gene_names,
    organism_name, organism_id, length, mass, function, keywords, go_terms.
    """
    record: dict[str, Any] = {
        "accession": entry.get("primaryAccession", ""),
        "entry_name": entry.get("uniProtkbId", ""),
        "entry_type": entry.get("entryType", ""),
        "protein_name": "",
        "gene_names": "",
        "organism_name": "",
        "organism_id": "",
        "length": "",
        "mass": "",
        "function": "",
        "keywords": "",
        "go_terms": "",
    }

    description = entry.get("proteinDescription") or {}
    recommended = description.get("recommendedName") or {}
    full_name = recommended.get("fullName") or {}
    record["protein_name"] = full_name.get("value", "")

    genes = entry.get("genes") or []
    names = []
    for gene in genes:
        value = (gene.get("geneName") or {}).get("value")
        if value:
            names.append(value)
        for synonym in gene.get("synonyms") or []:
            svalue = synonym.get("value")
            if svalue:
                names.append(svalue)
    record["gene_names"] = ", ".join(names)

    organism = entry.get("organism") or {}
    record["organism_name"] = organism.get("scientificName", "")
    record["organism_id"] = organism.get("taxonId", "")

    sequence = entry.get("sequence") or {}
    record["length"] = sequence.get("length", "")
    record["mass"] = sequence.get("molWeight", "")

    for comment in entry.get("comments") or []:
        if comment.get("commentType") == "FUNCTION":
            texts = comment.get("texts") or []
            if texts:
                record["function"] = texts[0].get("value", "")
            break

    keywords = entry.get("keywords") or []
    record["keywords"] = "; ".join(k.get("name", "") for k in keywords if k.get("name"))

    go_terms = entry.get("uniProtKBCrossReferences") or []
    go_list = []
    for xref in go_terms:
        if xref.get("database") == "GO":
            props = {p.get("key"): p.get("value") for p in xref.get("properties") or []}
            term = props.get("GoTerm", "")
            aspect = props.get("GoAspect", "")
            if term:
                go_list.append(f"{term} ({aspect})")
    record["go_terms"] = "; ".join(go_list)

    return record


def fetch_uniprot_entries(
    accessions: Sequence[str],
    session=None,
    batch_size: int = 100,
) -> list[dict]:
    """Fetch UniProtKB metadata for a batch of accessions.

    Uses the UniProt search endpoint, submitting at most ``batch_size`` accessions per request;
    the query string looks like ``accession:P69905 OR accession:P02340``.

    Args:
        accessions: list of UniProt accessions.
        session: reusable ``requests.Session``; if None, the shared layer creates a session with retries.
        batch_size: maximum number of accessions per request.

    Returns:
        List of flattened records (one dict per row). Empty list if the network is unavailable.
    """
    if not accessions:
        return []

    own_session = session is None
    if own_session:
        session = http_session(min_interval=0.34, retries=4)
    if session is None:
        LOGGER.warning("requests not available; skipping UniProt query")
        return []

    results: list[dict] = []
    try:
        for start in range(0, len(accessions), batch_size):
            chunk = [a for a in accessions[start : start + batch_size] if a]
            if not chunk:
                continue
            query = " OR ".join(f"accession:{acc}" for acc in chunk)
            url = f"{UNIPROT_BASE_URL}/uniprotkb/search"
            params = {
                "query": query,
                "format": "json",
                "fields": ",".join(QUERY_FIELDS),
                "size": str(len(chunk)),
            }
            LOGGER.info("Querying UniProt: %d accession(s)", len(chunk))
            try:
                response = session.get(url, params=params, timeout=60)
                response.raise_for_status()
                payload = response.json()
            except Exception as exc:  # noqa: BLE001
                LOGGER.warning("UniProt query failed (%d accession(s)): %s", len(chunk), exc)
                continue

            for entry in payload.get("results", []):
                results.append(parse_uniprot_entry(entry))
    finally:
        if own_session:
            session.close()

    LOGGER.info("UniProt returned %d record(s)", len(results))
    return results


def _main(argv: Optional[list[str]] = None) -> int:
    """Command-line entry point: query UniProt and print the results."""
    import argparse
    import json

    parser = argparse.ArgumentParser(
        prog="uniprot_client", description="UniProt metadata lookup (command-line self-check)"
    )
    parser.add_argument("accessions", nargs="+", help="UniProt accession(s)")
    args = parser.parse_args(argv)

    rows = fetch_uniprot_entries(args.accessions)
    if not rows:
        LOGGER.warning("No records found")
        return 1
    for row in rows:
        LOGGER.info(
            "%s | %s | %s | %s aa | %s",
            row.get("accession", ""),
            row.get("protein_name", ""),
            row.get("organism_name", ""),
            row.get("length", ""),
            row.get("gene_names", ""),
        )
    LOGGER.debug("Full records: %s", json.dumps(rows, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(_main())
