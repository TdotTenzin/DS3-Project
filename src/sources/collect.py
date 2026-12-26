"""Step 1 of the pipeline: collect raw data.  (`make data`)

This file does no cleverness. It calls each source in turn, leaves the raw
responses on disk, and tells you whether all three are reachable today.

Running it is optional in the sense that `make features` would fetch the same
things itself. It exists so that you find out in ten seconds, before a long
run, that ChEMBL is down or your wifi is not working.

Everything it fetches is cached in data/raw/, so running it twice is nearly
free, and the second run works with no internet at all.
"""

from __future__ import annotations

from src.config import (
    DISEASE_ID,
    DISEASE_NAME,
    DISEASE_TRIALS_QUERY,
    TOP_N_TARGETS,
    USE_SAMPLE_DATA,
    ensure_dirs,
)
from src.ids.mapping import extract_uniprot
from src.sources.chembl import fetch_target_compounds
from src.sources.opentargets import fetch_associated_targets
from src.sources.trials import fetch_trials, summarise_phases


def main() -> None:
    ensure_dirs()

    mode = "SAVED SNAPSHOTS (no internet needed)" if USE_SAMPLE_DATA else "LIVE APIs"
    print(f"Collecting for {DISEASE_NAME} [{DISEASE_ID}] using {mode}\n")

    # --- Open Targets: the backbone -----------------------------------------
    targets = fetch_associated_targets(DISEASE_ID, TOP_N_TARGETS)
    associated = targets["data"]["disease"]["associatedTargets"]
    rows = associated["rows"]
    print(f"  Open Targets ....... {len(rows)} of {associated['count']} associated genes")
    print(f"                       top gene: {rows[0]['target']['approvedSymbol']} "
          f"(score {rows[0]['score']:.3f})")

    # --- ChEMBL: a single probe on the top gene, to prove the chain works ----
    # The full per-gene pull happens in `make features`, where the results are
    # actually used. Doing it twice would only mean waiting twice.
    top_uniprot = extract_uniprot(rows[0]["target"].get("proteinIds"))
    compounds = fetch_target_compounds(top_uniprot)
    print(f"  ChEMBL ............. {compounds['n_compounds']} known drugs for "
          f"{rows[0]['target']['approvedSymbol']} ({top_uniprot}), "
          f"max phase {compounds['max_clinical_phase']}")

    # --- ClinicalTrials.gov: how much clinical activity the disease has ------
    studies = fetch_trials(DISEASE_TRIALS_QUERY)
    found = studies.get("studies", [])
    total = studies.get("totalCount", len(found))
    print(f"  ClinicalTrials.gov . {total} trials for '{DISEASE_TRIALS_QUERY}'")
    phases = summarise_phases(found)
    if phases:
        breakdown = ", ".join(f"{phase.replace('PHASE', 'phase ')}: {n}"
                              for phase, n in phases.items())
        print(f"                       first {len(found)} by phase — {breakdown}")

    print("\nAll three sources answered. Next:  make features")


if __name__ == "__main__":
    main()
