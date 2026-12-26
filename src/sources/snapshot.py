"""Save today's real API answers as the offline snapshots.  (`make snapshot`)

Why this file exists.

The repo used to ship invented sample data so the pipeline would run before the
API clients were written. That served its purpose and is now a liability: made
up numbers that look like results are the easiest way to put a wrong figure in
a presentation. These snapshots replace them with genuine saved responses.

What you get:
  - a demo that works with no internet, and cannot be broken on the day by
    someone else's server being down;
  - a frozen copy of the data, so a number in your write-up can be checked
    months later even after the databases have moved on;
  - tests that run in under a second without calling anyone.

Run this whenever you want to refresh the frozen copy:

    make snapshot

It always calls the live APIs, whatever USE_SAMPLE_DATA is set to, because a
snapshot of a snapshot would be pointless.
"""

from __future__ import annotations

import json
from datetime import UTC, datetime

from src.config import (
    DISEASE_ID,
    DISEASE_NAME,
    DISEASE_TRIALS_QUERY,
    SAMPLE_DIR,
    TOP_N_TARGETS,
    ensure_dirs,
)
from src.ids.mapping import extract_uniprot
from src.sources import chembl, trials
from src.sources.opentargets import fetch_associated_targets


def main() -> None:
    ensure_dirs()
    print(f"Refreshing offline snapshots for {DISEASE_NAME} from the live APIs.\n")

    # --- Open Targets --------------------------------------------------------
    open_targets = fetch_associated_targets(DISEASE_ID, TOP_N_TARGETS, use_sample=False)
    rows = open_targets["data"]["disease"]["associatedTargets"]["rows"]
    (SAMPLE_DIR / "opentargets_sample.json").write_text(json.dumps(open_targets, indent=2))
    print(f"  opentargets_sample.json  {len(rows)} genes")

    # --- ChEMBL, keyed by UniProt accession so any gene can be looked up -----
    chembl_snapshot: dict[str, dict] = {}
    trials_snapshot: dict[str, dict] = {}

    for position, row in enumerate(rows, start=1):
        uniprot = extract_uniprot(row["target"].get("proteinIds"))
        if not uniprot:
            continue

        summary = chembl.fetch_target_compounds(uniprot, use_sample=False)
        chembl_snapshot[uniprot] = summary

        # Save the trial query under exactly the expression the pipeline will
        # ask for later, so offline mode finds it rather than quietly
        # returning zero.
        # Both kinds of drug name, exactly as add_drug_evidence combines them.
        names = summary["drug_names"] + summary["drug_names_complex"]
        if names:
            capped = sorted(names)[: trials.TRIALS_MAX_DRUG_NAMES]
            expression = " OR ".join(f'"{name}"' for name in capped)
            trials_snapshot[expression] = trials.fetch_trials(
                DISEASE_TRIALS_QUERY,
                intervention=expression,
                page_size=1,
                use_sample=False,
            )

        print(f"    {position:>3}/{len(rows)}  {row['target']['approvedSymbol']:<10} "
              f"{summary['n_compounds']:>3} drugs", flush=True)

    (SAMPLE_DIR / "chembl_sample.json").write_text(json.dumps(chembl_snapshot, indent=2))
    print(f"\n  chembl_sample.json       {len(chembl_snapshot)} proteins")

    # --- ClinicalTrials.gov --------------------------------------------------
    disease_studies = trials.fetch_trials(DISEASE_TRIALS_QUERY, use_sample=False)
    payload = {
        "_snapshot": {
            "note": "Real API responses, saved for offline use. Not invented data.",
            "disease_id": DISEASE_ID,
            "disease_name": DISEASE_NAME,
            "trials_query": DISEASE_TRIALS_QUERY,
            "fetched_at": datetime.now(UTC).isoformat(),
        },
        "disease_studies": disease_studies,
        "intervention_queries": trials_snapshot,
    }
    (SAMPLE_DIR / "trials_sample.json").write_text(json.dumps(payload, indent=2))
    print(f"  trials_sample.json       {disease_studies.get('totalCount')} trials, "
          f"{len(trials_snapshot)} per-gene drug queries")

    print("\nSnapshots refreshed. Set USE_SAMPLE_DATA = True in src/config.py")
    print("to run the whole pipeline from them with no internet.")


if __name__ == "__main__":
    main()
