"""Check that the pipeline produces the table shape the app expects.

These tests never touch the internet. They build the table from the saved
snapshots in data/raw/sample/, which hold real API responses, so they are both
fast and honest about the data's real shape. See tests/conftest.py.
"""

from __future__ import annotations

import pandas as pd
import pytest

from src.features.build_table import (
    DRUG_DERIVED_DATATYPES,
    FEATURE_COLUMNS,
    LABEL_SOURCE_COLUMNS,
    build,
)
from src.model.train import score


@pytest.fixture(scope="module")
def table() -> pd.DataFrame:
    """The feature table, built once from the offline snapshots and reused."""
    return build()


def test_feature_table_has_the_agreed_columns(table):
    for column in ["ensembl_id", "symbol", "uniprot_id", "overall_score"]:
        assert column in table.columns
    for column in FEATURE_COLUMNS + LABEL_SOURCE_COLUMNS:
        assert column in table.columns


def test_no_drug_derived_column_is_used_as_a_feature():
    """The anti-circularity rule, enforced in code rather than in good intentions."""
    assert not set(FEATURE_COLUMNS) & set(LABEL_SOURCE_COLUMNS)


def test_open_targets_clinical_channel_stays_on_the_label_side():
    """Open Targets' `clinical` channel is built from known drugs.

    It arrives in the same list as the six evidence channels and looks exactly
    like them, so it is the most plausible way circular evidence could sneak
    into the features. This test is the tripwire.
    """
    for column in DRUG_DERIVED_DATATYPES.values():
        assert column not in FEATURE_COLUMNS
        assert column in LABEL_SOURCE_COLUMNS


def test_ranking_is_ordered_and_complete(table):
    ranked = score(table)
    assert list(ranked["rank"]) == sorted(ranked["rank"])
    assert ranked["model_score"].is_monotonic_decreasing
    assert ranked["ensembl_id"].is_unique


def test_scores_are_real_numbers_in_range(table):
    """Open Targets scores always sit between 0 and 1. A value outside that
    range means something was parsed wrongly, not that a gene is remarkable."""
    for column in ["overall_score", *FEATURE_COLUMNS]:
        assert table[column].between(0.0, 1.0).all(), f"{column} out of range"


def test_drug_columns_are_whole_numbers_not_text(table):
    """Counts arriving as text is the classic quiet parsing failure: the table
    still looks right, and every comparison made afterwards is wrong."""
    for column in ["n_compounds", "max_clinical_phase", "n_trials"]:
        assert pd.api.types.is_integer_dtype(table[column]), f"{column} is not an integer"
        assert (table[column] >= 0).all()

    # ChEMBL's phase scale stops at 4 (approved for use in patients).
    assert table["max_clinical_phase"].max() <= 4


def test_the_data_is_real_not_invented(table):
    """A guard against ever quietly going back to made-up numbers.

    Real pancreatic cancer data has KRAS in it, and has far more genes with no
    known drug than with one. If either stops being true, something upstream
    changed and the whole ranking deserves a second look.
    """
    assert "KRAS" in table["symbol"].values

    undrugged = int((table["n_compounds"] == 0).sum())
    drugged = int((table["n_compounds"] > 0).sum())
    assert undrugged > drugged, (
        "Most genes should have no known drug. If most do, the join is probably "
        "attaching the same compounds to every gene."
    )


def test_genes_without_drugs_have_no_trials(table):
    """The gene-to-trial link runs through drug names. No name, no trials.

    Anything else would mean trials being counted for a gene we cannot name a
    drug for, which would be a number with nothing behind it. Both kinds of
    name count here, because both are used to search the trial registry.
    """
    nameless = table[(table["drug_names"] == "") & (table["drug_names_complex"] == "")]
    assert (nameless["n_trials"] == 0).all()


def test_complex_evidence_is_counted_separately_from_direct(table):
    """A drug on a complex is weaker evidence than a drug on the protein.

    They stay in two columns so nobody has to take it on trust that the
    distinction was made. RRM1 is the case that motivated this: ChEMBL files
    gemcitabine against ribonucleotide reductase, the two-subunit enzyme, and
    the old code dropped it entirely.
    """
    assert "n_compounds_complex" in table.columns

    rrm1 = table[table["symbol"] == "RRM1"]
    if len(rrm1):  # only meaningful while pancreatic cancer is the disease
        row = rrm1.iloc[0]
        assert row["n_compounds"] == 0, "no drug acts on RRM1 alone"
        assert row["n_compounds_complex"] > 0, "but several act on the complex"
        assert "GEMCITABINE" in row["drug_names_complex"].upper()
