"""What the project does, what it does not claim, and where the data came from.

Write this page as you go. The most likely criticism of the finished project is
that a ranked gene list implies more than it supports, so pre-empt it here.
"""

from __future__ import annotations

import json
import sys
from datetime import UTC, datetime
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[3]))

import pandas as pd  # noqa: E402
import streamlit as st  # noqa: E402

from src.config import (  # noqa: E402
    DISEASE_ID,
    DISEASE_NAME,
    DISEASE_TRIALS_QUERY,
    RANKED_TABLE,
    SAMPLE_DIR,
    TOP_N_TARGETS,
    TRIALS_MAX_DRUG_NAMES,
    USE_SAMPLE_DATA,
)

st.set_page_config(page_title="Methods", page_icon="📋")
st.title("Methods and limitations")

if USE_SAMPLE_DATA:
    st.info(
        "**Offline mode.** The numbers come from saved snapshots in "
        "`data/raw/sample/` rather than from live API calls. Those snapshots "
        "are real responses from the same three databases, not invented data, "
        "so the figures match a live run. See the date below.",
        icon="💾",
    )

st.header("What this is")
st.write(
    f"A ranking of candidate therapeutic targets for **{DISEASE_NAME}** "
    f"(`{DISEASE_ID}`), assembled from public evidence."
)
st.write(
    "The disease is **provisional**. The team has not chosen between research "
    "directions A, B and C yet, so pancreatic cancer is a working default "
    "rather than a decision. Nothing in the pipeline is specific to it: change "
    "three values in `src/config.py`, re-run, and every number here is "
    "recomputed for a different disease."
)

st.header("Where the numbers come from")

PROVENANCE = [
    (
        "`overall_score` and the six evidence channels",
        "Open Targets Platform",
        f"GraphQL, top {TOP_N_TARGETS} genes associated with `{DISEASE_ID}`",
    ),
    (
        "`n_compounds`, `max_clinical_phase`, `drug_names`",
        "ChEMBL",
        "UniProt accession → ChEMBL target → curated `mechanism` records",
    ),
    (
        "`n_compounds_complex`, `drug_names_complex`",
        "ChEMBL",
        "the same, for drugs filed against a complex containing the protein",
    ),
    (
        "`n_trials`",
        "ClinicalTrials.gov v2",
        f'trials for "{DISEASE_TRIALS_QUERY}" naming any of the gene\'s drugs',
    ),
    (
        "`clinical_score`",
        "Open Targets",
        "its own drug-derived channel, kept on the label side",
    ),
    (
        "the written notes",
        "your team",
        "a CSV anyone can edit, no Python needed",
    ),
]

st.table(
    pd.DataFrame(PROVENANCE, columns=["Column", "Source", "How it is fetched"])
)

st.header("What it does not claim")
st.write(
    "A high rank means a gene has more supporting evidence in these databases "
    "than a lower-ranked gene. It does not mean the gene is druggable, that a "
    "drug against it would work, or that anything here is clinically actionable."
)

st.header("Known limitations")
st.markdown(
    f"""
- **Trial matching is approximate.** ClinicalTrials.gov records drug names, not
  gene identifiers, so the gene-to-trial link runs through compound names. A
  gene whose drug has a famous name looks busier than one whose drug is still
  called `XL-844`, and a drug used for several diseases inflates the count.
- **Very well-studied genes have their trials undercounted.** A gene with more
  than {TRIALS_MAX_DRUG_NAMES} known compounds is searched using only its first
  {TRIALS_MAX_DRUG_NAMES} drug names, because the search URL would otherwise be
  rejected. EGFR is the clearest example in the current table.
- **ChEMBL's `mechanism` table is curated, so it is clean but incomplete.** A
  compound someone measured once and never followed up does not appear. This is
  a deliberate trade: the alternative table returns tens of thousands of rows
  of noise per well-studied gene.
- **Drugs against a complex are counted separately, and are weaker evidence.**
  ChEMBL files some drugs against a multi-protein machine rather than against
  one protein. Gemcitabine, the standard chemotherapy for pancreatic cancer, is
  filed against ribonucleotide reductase — the enzyme — not against RRM1, the
  subunit. Those drugs appear in `n_compounds_complex`, never in `n_compounds`,
  because they do not show that *this* protein is the thing being hit. Every
  subunit of the same complex gets the same list, so the evidence cannot
  distinguish between them.
- **Drugs against a protein *family* are discarded entirely.** A compound filed
  against "RAS" is not evidence about KRAS specifically. This is deliberately
  conservative and will miss some real activity.
- **One famous drug can dominate the trial counts.** RRM1, RRM2 and RRM2B each
  show over a thousand matching trials, because gemcitabine appears in most
  pancreatic cancer trials and all three are subunits of its target. That
  number is real but it says far more about gemcitabine than about those three
  genes. Treat a large `n_trials` as a flag to go and look, not as a finding.
- **Open Targets' `clinical` channel is excluded from the features on purpose.**
  It is built from known drugs, so using it to predict known drugs would be
  circular. It is kept in the table as `clinical_score` so you can see it.
- **Unlabelled genes are not negatives.** A gene with no known drug may simply
  be one nobody has tried, which is exactly what the project claims to find.
- **Class imbalance is severe**, so accuracy is not reported. Precision@20 and
  PR-AUC are the meaningful numbers.
- **Evidence is not independent.** Well-studied genes score highly across
  several channels partly because they are well studied.
- **Open Targets scores are derived, not raw.** They are themselves the output
  of someone else's weighting of underlying evidence, so this project is
  ranking a ranking.
"""
)

st.header("Data versions")

snapshot_file = SAMPLE_DIR / "trials_sample.json"
if snapshot_file.exists():
    note = json.loads(snapshot_file.read_text()).get("_snapshot", {})
    if note.get("fetched_at"):
        fetched = datetime.fromisoformat(note["fetched_at"])
        age = (datetime.now(UTC) - fetched).days
        st.write(
            f"Offline snapshots last refreshed **{fetched:%d %B %Y}** "
            f"({age} days ago). Refresh them with `make snapshot`."
        )

if RANKED_TABLE.exists():
    built = datetime.fromtimestamp(RANKED_TABLE.stat().st_mtime, tz=UTC)
    ranked = pd.read_parquet(RANKED_TABLE)
    st.write(
        f"Current ranking built **{built:%d %B %Y, %H:%M} UTC**, "
        f"covering {len(ranked)} genes."
    )

st.caption(
    "Every raw API response is kept in `data/raw/`, each with a `.meta.json` "
    "file recording the exact request and the time it was fetched. If anyone "
    "asks where a number came from, that is the answer."
)
