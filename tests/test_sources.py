"""Checks on the bits of the API clients that turn messy replies into numbers.

No internet needed. These test the parsing, which is where the real bugs are:
the APIs themselves are somebody else's problem, but misreading what they send
back is ours.
"""

from __future__ import annotations

from src.sources.chembl import _to_phase, empty_summary
from src.sources.trials import summarise_phases


def test_phase_survives_every_shape_chembl_sends_it_in():
    """ChEMBL writes the same number four different ways depending on which
    table it comes from. All four have to mean the same thing here."""
    assert _to_phase(4) == 4            # mechanism table: a plain integer
    assert _to_phase("4") == 4          # sometimes a string
    assert _to_phase("4.0") == 4        # molecule table: a decimal string
    assert _to_phase(4.0) == 4          # and sometimes a float


def test_unknown_phase_becomes_zero_not_a_crash():
    """A missing phase means "no trials recorded", which is a real answer.

    Zero is right here, and it is on the label side of the table, so a gene is
    never penalised as a *feature* for being understudied.
    """
    assert _to_phase(None) == 0
    assert _to_phase("") == 0
    assert _to_phase("unknown") == 0


def test_a_protein_with_no_drugs_still_has_the_full_shape():
    """Every downstream line reads the same keys whether or not drugs exist,
    so nothing has to check "did this work?" before using the answer."""
    summary = empty_summary("Q9NOTREAL")
    assert summary["n_compounds"] == 0
    assert summary["max_clinical_phase"] == 0
    assert summary["drug_names"] == []
    assert summary["compounds"] == []


def test_trials_with_no_phase_are_counted_not_dropped():
    """Plenty of real trials have no phase: observational studies, registries.

    Silently dropping them would undercount clinical activity, so they land in
    their own bucket instead.
    """
    studies = [
        {"protocolSection": {"designModule": {"phases": ["PHASE2"]}}},
        {"protocolSection": {"designModule": {}}},
        {"protocolSection": {}},
    ]
    counts = summarise_phases(studies)
    assert counts["PHASE2"] == 1
    assert counts["NOT_APPLICABLE"] == 2


def test_a_trial_in_two_phases_counts_in_both():
    """A "phase 1/2" trial is genuinely both, and is recorded that way."""
    studies = [{"protocolSection": {"designModule": {"phases": ["PHASE1", "PHASE2"]}}}]
    counts = summarise_phases(studies)
    assert counts == {"PHASE1": 1, "PHASE2": 1}
