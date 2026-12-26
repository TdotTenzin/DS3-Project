"""Small checks on the gene identifier layer.

Testing the joins, not the models, is the advice: three or four cases here
catch almost every real bug in a project like this. Run them with:  make test
"""

from __future__ import annotations

import pandas as pd
import pytest

from src.ids.mapping import build_id_table, extract_uniprot, is_ensembl_gene_id, safe_merge


def test_recognises_valid_ensembl_ids():
    assert is_ensembl_gene_id("ENSG00000141510")
    assert not is_ensembl_gene_id("TP53")          # that is a symbol
    assert not is_ensembl_gene_id("P04637")        # that is a UniProt accession
    assert not is_ensembl_gene_id("ENSG123")       # too short


def test_prefers_the_reviewed_uniprot_entry():
    protein_ids = [
        {"id": "A0A1B2", "source": "uniprot_trembl"},
        {"id": "P04637", "source": "uniprot_swissprot"},
    ]
    assert extract_uniprot(protein_ids) == "P04637"


def test_missing_uniprot_is_none_not_a_crash():
    assert extract_uniprot(None) is None
    assert extract_uniprot([]) is None
    assert extract_uniprot([{"id": "X", "source": "ensembl"}]) is None


def test_id_table_has_one_row_per_gene():
    rows = [
        {"target": {"id": "ENSG00000141510", "approvedSymbol": "TP53", "proteinIds": []}},
        {"target": {"id": "ENSG00000141510", "approvedSymbol": "TP53", "proteinIds": []}},
    ]
    assert len(build_id_table(rows)) == 1


def test_safe_merge_refuses_to_silently_lose_rows():
    """A duplicated key on the right-hand side would quietly inflate the table.

    This is the bug that eats weeks. The wrapper turns it into a loud error.
    """
    left = pd.DataFrame({"ensembl_id": ["A", "B"], "score": [1.0, 2.0]})
    duplicated = pd.DataFrame({"ensembl_id": ["A", "A"], "note": ["x", "y"]})

    with pytest.raises(ValueError):
        safe_merge(left, duplicated, on="ensembl_id")
