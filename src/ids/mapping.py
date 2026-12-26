"""Translating between the three ways genes get named.

This small module is where most student bioinformatics projects quietly break,
which is why it is written early and has tests.

The same gene has three names depending on who is talking:
  - Ensembl gene ID   ENSG00000141510   (Open Targets uses this)
  - Gene symbol       TP53              (GEO and humans use this)
  - UniProt accession P04637            (ChEMBL uses this)

We pick Ensembl gene ID as the single primary key. Everything else maps to it.
"""

from __future__ import annotations

import re

import pandas as pd

ENSEMBL_PATTERN = re.compile(r"^ENSG\d{11}$")


def is_ensembl_gene_id(value: str) -> bool:
    """True if this looks like a valid Ensembl human gene ID."""
    return bool(ENSEMBL_PATTERN.match(str(value).strip()))


def extract_uniprot(protein_ids: list[dict] | None) -> str | None:
    """Pull the UniProt accession out of an Open Targets proteinIds list.

    Open Targets returns several identifiers per target, e.g.
        [{"id": "P04637", "source": "uniprot_swissprot"}, ...]
    We want the reviewed (Swiss-Prot) one, and fall back to any UniProt entry.
    """
    if not protein_ids:
        return None

    for entry in protein_ids:
        if entry.get("source") == "uniprot_swissprot":
            return entry.get("id")

    for entry in protein_ids:
        if str(entry.get("source", "")).startswith("uniprot"):
            return entry.get("id")

    return None


def build_id_table(rows: list[dict]) -> pd.DataFrame:
    """Build the lookup table: one row per gene, three names side by side."""
    records = []
    for row in rows:
        target = row["target"]
        records.append(
            {
                "ensembl_id": target["id"],
                "symbol": target.get("approvedSymbol"),
                "uniprot_id": extract_uniprot(target.get("proteinIds")),
            }
        )
    return pd.DataFrame(records).drop_duplicates(subset="ensembl_id")


def safe_merge(left: pd.DataFrame, right: pd.DataFrame, on: str, how: str = "left") -> pd.DataFrame:
    """Join two tables and complain loudly if the row count changed.

    Two things go wrong in a join, and both are silent:
      - rows vanish, because a key did not match (an inner join dropping genes);
      - rows multiply, because the right-hand table has the same key twice.

    A left join should change the row count in neither direction, so any change
    at all is a bug. This wrapper makes it impossible to miss.
    """
    before = len(left)
    merged = left.merge(right, on=on, how=how)
    after = len(merged)

    if how == "left" and after != before:
        direction = "lost" if after < before else "duplicated"
        raise ValueError(
            f"Merge on '{on}' {direction} rows: {before} -> {after}. "
            f"Check for duplicate or missing keys in the right-hand table."
        )
    return merged
