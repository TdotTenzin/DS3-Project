"""ClinicalTrials.gov: how much clinical activity exists for a disease or drug.

Important limitation, worth writing in your methods section: this database
knows drug names, not gene IDs. Linking a gene to a trial therefore runs
through compound names from ChEMBL and is approximate, not exact. A gene with
a famous drug will look busy; a gene whose drug has an obscure code name will
look quiet even if it is not.

Only the v2 API works; any tutorial using v1 is out of date.

    python -m src.sources.trials
    python -m src.sources.trials sotorasib
"""

from __future__ import annotations

import json

from src.config import (
    SAMPLE_DIR,
    TRIALS_BASE,
    TRIALS_MAX_DRUG_NAMES,
    USE_SAMPLE_DATA,
)
from src.sources import http
from src.sources.cache import read_cache, write_cache

SAMPLE_FILE = SAMPLE_DIR / "trials_sample.json"

# The only fields we use. Asking for fewer fields makes the reply much smaller
# than the full study record, which runs to hundreds of lines per trial.
TRIAL_FIELDS = "NCTId,BriefTitle,Phase,OverallStatus,LeadSponsorName"


def fetch_trials(
    condition: str,
    intervention: str | None = None,
    page_size: int = 50,
    use_sample: bool | None = None,
) -> dict:
    """Trials matching a condition, optionally narrowed to one drug name.

    `intervention` accepts ClinicalTrials.gov's own search syntax, so
    "sotorasib OR adagrasib" finds trials of either drug in one request.
    """
    if use_sample is None:
        use_sample = USE_SAMPLE_DATA

    if use_sample:
        snapshot = json.loads(SAMPLE_FILE.read_text())
        if intervention is None:
            return snapshot["disease_studies"]
        return snapshot.get("intervention_queries", {}).get(
            intervention, {"studies": [], "totalCount": 0}
        )

    request = {"condition": condition, "intervention": intervention, "size": page_size}

    cached = read_cache("trials", request)
    if cached is not None:
        return cached

    params = {
        "query.cond": condition,
        "pageSize": page_size,
        "fields": TRIAL_FIELDS,
        # Without this, the reply says nothing about how many trials matched
        # in total, only how many are on this page.
        "countTotal": "true",
    }
    if intervention:
        params["query.intr"] = intervention

    data = http.get(TRIALS_BASE, params=params).json()
    write_cache("trials", request, data)
    return data


def count_trials_for_drugs(
    condition: str,
    drug_names: list[str],
    use_sample: bool | None = None,
) -> int:
    """How many trials of ANY of these drugs exist for this condition.

    One request for the whole list, not one per drug. ClinicalTrials.gov
    understands "drugA OR drugB", so a gene with twelve known drugs costs one
    call rather than twelve.

    Returns 0 when the gene has no known drugs, which is the honest answer:
    we cannot find trials for a gene we cannot name a drug for.
    """
    if not drug_names:
        return 0

    # Cap the list. A handful of very well-studied proteins have hundreds of
    # known compounds, and a URL that long gets rejected by the server.
    capped = sorted(drug_names)[:TRIALS_MAX_DRUG_NAMES]

    # Quote each name so a two-word drug name stays one search term.
    expression = " OR ".join(f'"{name}"' for name in capped)

    result = fetch_trials(condition, intervention=expression, page_size=1, use_sample=use_sample)
    return int(result.get("totalCount", 0))


def summarise_phases(studies: list[dict]) -> dict[str, int]:
    """Count how many trials sit at each phase. Useful for the methods page."""
    counts: dict[str, int] = {}
    for study in studies:
        phases = (
            study.get("protocolSection", {}).get("designModule", {}).get("phases")
            or ["NOT_APPLICABLE"]
        )
        for phase in phases:
            counts[phase] = counts.get(phase, 0) + 1
    return dict(sorted(counts.items()))


if __name__ == "__main__":
    import sys

    from src.config import DISEASE_TRIALS_QUERY

    if len(sys.argv) > 1:
        drug = " ".join(sys.argv[1:])
        total = count_trials_for_drugs(DISEASE_TRIALS_QUERY, [drug])
        print(f'"{drug}" in {DISEASE_TRIALS_QUERY}: {total} trials')
    else:
        data = fetch_trials(DISEASE_TRIALS_QUERY)
        studies = data.get("studies", [])
        print(f"{data.get('totalCount', len(studies))} studies for {DISEASE_TRIALS_QUERY}")
        print(f"  (showing phase breakdown of the first {len(studies)})")
        for phase, count in summarise_phases(studies).items():
            print(f"    {phase:<16} {count}")
