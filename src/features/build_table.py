"""Step 2 of the pipeline: build one tidy table.  (`make features`)

Everything downstream reads this single table: one row per gene, one column per
piece of evidence. Deciding these columns early is what stops the project from
being redesigned every time a teammate has an idea.

THE SCHEMA — the agreed columns of the target table:

  ensembl_id          str    primary key
  symbol              str    human-readable gene name
  uniprot_id          str    for joining to ChEMBL
  overall_score       float  Open Targets overall association score
  genetic_score       float  \\
  somatic_score       float   |
  expression_score    float   |- evidence channels, used as model FEATURES
  pathway_score       float   |
  animal_score        float   |
  literature_score    float  /
  n_compounds         int    drugs on this protein alone, LABEL not features
  n_compounds_complex int    drugs on a complex containing it, LABEL side
  max_clinical_phase  int    0-4, used for the LABEL not features
  n_trials            int    trial count, used for the LABEL not features
  clinical_score      float  Open Targets' own drug channel, LABEL side only
  drug_names          str    the drugs behind those numbers, for the app
  drug_names_complex  str    the complex-level ones, kept visibly separate

Why the split matters: if drug-derived columns are used as features AND as the
label, the model is just copying a score that already exists. It will report an
impressive number and mean nothing. Keep the two groups apart.

A trap found when the real Open Targets data arrived: Open Targets publishes an
evidence channel called `clinical`, which is built from known drugs. It looks
exactly like the six evidence channels and sits beside them in the same list,
but it belongs on the label side of the wall, not the feature side. Using it as
a feature would be the circularity above, wearing a disguise. It is kept here
as `clinical_score` so the project can see it and talk about it, and it is
listed in LABEL_SOURCE_COLUMNS so it can never become a feature by accident.
"""

from __future__ import annotations

import pandas as pd

from src.config import (
    DISEASE_ID,
    DISEASE_NAME,
    DISEASE_TRIALS_QUERY,
    FEATURE_TABLE,
    TOP_N_TARGETS,
    ensure_dirs,
)
from src.ids.mapping import build_id_table, safe_merge
from src.sources.chembl import empty_summary, fetch_target_compounds
from src.sources.opentargets import fetch_associated_targets
from src.sources.trials import count_trials_for_drugs

# Open Targets names its evidence channels like this. We rename them to short
# column names so the rest of the code is readable.
DATATYPE_COLUMNS = {
    "genetic_association": "genetic_score",
    "somatic_mutation": "somatic_score",
    "rna_expression": "expression_score",
    "affected_pathway": "pathway_score",
    "animal_model": "animal_score",
    "literature": "literature_score",
}

# The columns the model is allowed to learn from. Nothing drug-derived here.
FEATURE_COLUMNS = list(DATATYPE_COLUMNS.values())

# The columns used to decide what counts as a "good" target. Never features.
LABEL_SOURCE_COLUMNS = [
    "n_compounds",
    "n_compounds_complex",
    "max_clinical_phase",
    "n_trials",
    "clinical_score",
]

# Open Targets' drug channel. Named here, deliberately apart from
# DATATYPE_COLUMNS above, so that nothing can sweep it into the features.
DRUG_DERIVED_DATATYPES = {"clinical": "clinical_score"}


def _evidence_scores(row: dict) -> dict:
    """Flatten one target's evidence channels into named columns, 0.0 if absent.

    Absent means "no evidence of this kind was found", which really is zero,
    not missing. Most genes have evidence in only two or three of the channels.
    """
    columns = {**DATATYPE_COLUMNS, **DRUG_DERIVED_DATATYPES}
    scores = {column: 0.0 for column in columns.values()}
    for entry in row.get("datatypeScores") or []:
        column = columns.get(entry["id"])
        if column:
            scores[column] = float(entry["score"])
    return scores


def add_drug_evidence(table: pd.DataFrame, condition: str) -> pd.DataFrame:
    """Fill in the drug and trial columns, one gene at a time.

    This is the slow step of the pipeline, because it asks ChEMBL and
    ClinicalTrials.gov about every gene in turn. Every answer is cached, so it
    is slow exactly once; a second run reads from disk and takes seconds.

    The chain is: gene -> UniProt accession -> ChEMBL drugs -> drug names ->
    trials mentioning those names. Each hop can fail to match, and a gene that
    falls off the chain gets zeros rather than being dropped from the table.
    """
    records = []

    for position, row in enumerate(table.itertuples(index=False), start=1):
        uniprot = getattr(row, "uniprot_id", None)
        summary = fetch_target_compounds(uniprot) if uniprot else None

        if summary is None:
            summary = empty_summary(uniprot)

        direct_names = summary.get("drug_names", [])
        complex_names = summary.get("drug_names_complex", [])

        # Trials are counted over both kinds. The question "how much clinical
        # activity touches this protein" is not answered by ignoring the drug
        # that hits the machine it sits in.
        n_trials = count_trials_for_drugs(condition, direct_names + complex_names)

        records.append(
            {
                "ensembl_id": row.ensembl_id,
                "n_compounds": int(summary.get("n_compounds", 0)),
                "n_compounds_complex": int(summary.get("n_compounds_complex", 0)),
                "max_clinical_phase": int(summary.get("max_clinical_phase", 0)),
                "n_trials": int(n_trials),
                # Stored as one string rather than a list, because a list in a
                # spreadsheet column is awkward for everyone downstream.
                "drug_names": ", ".join(direct_names),
                "drug_names_complex": ", ".join(complex_names),
            }
        )

        latest = records[-1]
        print(
            f"    {position:>3}/{len(table)}  {str(row.symbol):<10} "
            f"{latest['n_compounds']:>3} direct "
            f"{latest['n_compounds_complex']:>3} complex, "
            f"phase {latest['max_clinical_phase']}, "
            f"{latest['n_trials']:>4} trials",
            flush=True,
        )

    drug_table = pd.DataFrame(records)
    return safe_merge(table, drug_table, on="ensembl_id")


def build(with_drug_evidence: bool = True) -> pd.DataFrame:
    """Turn the raw sources into the gene-level feature table.

    `with_drug_evidence=False` skips the ChEMBL and trials pass and leaves
    those columns at zero. The tests use it so that checking the table's shape
    does not depend on the internet.
    """
    ensure_dirs()

    raw = fetch_associated_targets(DISEASE_ID, TOP_N_TARGETS)
    rows = raw["data"]["disease"]["associatedTargets"]["rows"]

    # Identifiers first: ensembl_id, symbol, uniprot_id.
    table = build_id_table(rows)

    # Then the scores, matched up by position (same source list, same order).
    scores = pd.DataFrame(
        [
            {
                "ensembl_id": r["target"]["id"],
                "overall_score": float(r["score"]),
                **_evidence_scores(r),
            }
            for r in rows
        ]
    )
    table = safe_merge(table, scores, on="ensembl_id")

    # Drug and trial columns, from ChEMBL and ClinicalTrials.gov.
    if with_drug_evidence:
        print(f"  Looking up drugs and trials for {len(table)} genes:")
        table = add_drug_evidence(table, DISEASE_TRIALS_QUERY)

    # Whatever happened above, every agreed column exists and is numeric.
    for column in LABEL_SOURCE_COLUMNS:
        if column not in table.columns:
            table[column] = 0
    for column in ("drug_names", "drug_names_complex"):
        if column not in table.columns:
            table[column] = ""

    # A safety check that would have caught a silent join failure.
    assert table["ensembl_id"].is_unique, "Duplicate genes in the feature table"
    assert len(table) == len(rows), f"Row count changed: {len(rows)} -> {len(table)}"

    return table


def main() -> None:
    table = build()
    table.to_parquet(FEATURE_TABLE, index=False)

    direct = int((table["n_compounds"] > 0).sum())
    any_drug = int(((table["n_compounds"] + table["n_compounds_complex"]) > 0).sum())
    approved = int((table["max_clinical_phase"] >= 4).sum())

    print(f"\nBuilt feature table for {DISEASE_NAME}")
    print(f"  {len(table)} genes x {len(table.columns)} columns")
    print(f"  {direct} genes have a drug acting on the protein itself")
    print(f"  {any_drug} once drugs against a complex containing it are counted too")
    print(f"  {approved} have a drug that reached approval (phase 4)")
    print(f"  {len(table) - any_drug} have nothing at all, the interesting group")
    print(f"  saved to {FEATURE_TABLE.relative_to(FEATURE_TABLE.parents[2])}")
    print("\nNext:  make train")


if __name__ == "__main__":
    main()
