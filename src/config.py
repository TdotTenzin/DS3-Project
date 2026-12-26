"""Central settings for the whole project.

Every other file imports its settings from here, so when you want to change the
disease, you change ONE line, not twenty.
"""

import os
from pathlib import Path

# ---------------------------------------------------------------------------
# Where things live on disk.
# ---------------------------------------------------------------------------
# Path(__file__) is this file. .parent.parent walks up to the project folder.
PROJECT_ROOT = Path(__file__).resolve().parent.parent

DATA_DIR = PROJECT_ROOT / "data"
RAW_DIR = DATA_DIR / "raw"            # untouched downloads
PROCESSED_DIR = DATA_DIR / "processed"  # tidy tables the app reads
CURATION_DIR = DATA_DIR / "curation"    # CSVs your teammates edit
SAMPLE_DIR = RAW_DIR / "sample"         # fake data shipped with the repo

# The files the pipeline produces. Named here so nothing hardcodes a filename.
FEATURE_TABLE = PROCESSED_DIR / "target_features.parquet"
RANKED_TABLE = PROCESSED_DIR / "ranked_targets.parquet"
TARGET_NOTES = CURATION_DIR / "target_notes.csv"

# ---------------------------------------------------------------------------
# Which disease. Change these values to re-point the whole pipeline.
# ---------------------------------------------------------------------------
# PROVISIONAL. The team has not chosen between research directions A, B and C
# yet, so pancreatic cancer is a working default, not a decision. Nothing in
# the code assumes this disease: change the three values below and re-run
# `make all` and every number in the dashboard is recomputed.
#
# To find the ID for a different disease, run:
#     python -m src.sources.opentargets "type 2 diabetes"
# and copy the ID it prints.
#
# A note on ID formats: older Open Targets tutorials use EFO IDs like
# EFO_0002618. Open Targets has since moved to MONDO IDs for most cancers, and
# EFO_0002618 now returns nothing at all. Always confirm an ID with the search
# command above rather than trusting a tutorial.
DISEASE_ID = "MONDO_0005192"
DISEASE_NAME = "Exocrine pancreatic carcinoma"

# ClinicalTrials.gov does not know MONDO or EFO IDs, only free text. This is
# the wording we search trials with, kept separate because the plain-English
# name a trial registry uses is rarely the ontology's formal name.
DISEASE_TRIALS_QUERY = "pancreatic cancer"

# How many targets to pull while you are still prototyping. Keep it small.
# Open Targets has ~11,500 genes associated with pancreatic cancer; the top 50
# is enough to see the shape of the thing and keeps a full run under a minute.
TOP_N_TARGETS = 50

# ---------------------------------------------------------------------------
# Switches
# ---------------------------------------------------------------------------
# While True, the pipeline uses the snapshots in data/raw/sample/ instead of
# calling the real APIs. Those snapshots are now genuine saved responses from
# Open Targets, ChEMBL and ClinicalTrials.gov, not invented numbers, so sample
# mode gives you the same answers as a live run. Use it on a train, in a room
# with bad wifi, or when you want a demo that cannot be broken by someone
# else's server being down.
#
# Change this line to switch permanently.
USE_SAMPLE_DATA = False

# You can also override it for a single command without editing anything,
# which is handy on a train or five minutes before a demo:
#     BIOINTEL_SAMPLE_DATA=1 make all      (offline, from the snapshots)
#     BIOINTEL_SAMPLE_DATA=0 make all      (live APIs)
_override = os.environ.get("BIOINTEL_SAMPLE_DATA")
if _override is not None:
    USE_SAMPLE_DATA = _override.strip().lower() not in ("0", "", "false", "no")

# How many ChEMBL compounds to pull per target, and how many drug names to put
# in one ClinicalTrials.gov query. Both are caps that keep a single request
# from returning tens of thousands of rows.
CHEMBL_PAGE_LIMIT = 200
TRIALS_MAX_DRUG_NAMES = 20

# A courtesy pause between live API calls, in seconds. These are free public
# services run by public research institutes; hammering them is both rude and
# a good way to get your address blocked.
API_PAUSE_SECONDS = 0.2

# Identifies this project to the APIs we call. Deliberately generic: it carries
# no personal information about you or your team.
USER_AGENT = "BioIntelAI/0.1 (student research project)"

# Fixing the random seed means the ranking does not change between meetings.
RANDOM_SEED = 42

# ---------------------------------------------------------------------------
# Public API addresses, kept in one place.
# ---------------------------------------------------------------------------
OPENTARGETS_GRAPHQL = "https://api.platform.opentargets.org/api/v4/graphql"
CHEMBL_BASE = "https://www.ebi.ac.uk/chembl/api/data"
TRIALS_BASE = "https://clinicaltrials.gov/api/v2/studies"


def ensure_dirs() -> None:
    """Create the data folders if they do not exist yet. Safe to call always."""
    for folder in (RAW_DIR, PROCESSED_DIR, CURATION_DIR, SAMPLE_DIR):
        folder.mkdir(parents=True, exist_ok=True)
