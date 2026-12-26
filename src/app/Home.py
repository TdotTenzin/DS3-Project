"""The dashboard's front page: the ranked target table.

Start it with:  make app      (or: streamlit run src/app/Home.py)

The rule this file obeys: it reads data/processed/ and nothing else. No API
calls live here. If you ever find yourself importing src/sources/ into a page,
the design has slipped and the demo will break in front of your examiners.
"""

from __future__ import annotations

import sys
from pathlib import Path

# Streamlit runs this file directly, so Python does not automatically know where
# the project root is. These two lines tell it, which makes "from src.config
# import ..." work. Every page needs them.
sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

import pandas as pd  # noqa: E402
import streamlit as st  # noqa: E402

from src.config import DISEASE_ID, DISEASE_NAME, RANKED_TABLE, USE_SAMPLE_DATA  # noqa: E402

st.set_page_config(page_title="BioIntel AI", page_icon="🧬", layout="wide")


@st.cache_data
def load_ranked() -> pd.DataFrame:
    """Read the ranking from disk. Cached, so switching pages is instant."""
    return pd.read_parquet(RANKED_TABLE)


st.title("BioIntel AI")
st.caption(
    f"Therapeutic target prioritisation · {DISEASE_NAME} ({DISEASE_ID}) · "
    f"{'saved snapshots' if USE_SAMPLE_DATA else 'live data'} from Open Targets, "
    "ChEMBL and ClinicalTrials.gov"
)
st.caption(
    "The disease is provisional: the team has not chosen between research "
    "directions A, B and C yet."
)

if not RANKED_TABLE.exists():
    st.warning(
        "No ranking found yet. In your Terminal, inside the project folder, run:\n\n"
        "```\nmake data\nmake features\nmake train\n```"
    )
    st.stop()

ranked = load_ranked()

# --- Summary numbers across the top -----------------------------------------
one, two, three, four = st.columns(4)
one.metric("Genes ranked", len(ranked))
two.metric("Top score", f"{ranked['model_score'].max():.3f}")
three.metric("Evidence channels", 6)
four.metric(
    "With a known drug",
    int(((ranked["n_compounds"] + ranked["n_compounds_complex"]) > 0).sum()),
    help="Genes with at least one drug in ChEMBL, counting drugs that act on a "
    "complex the protein belongs to as well as drugs that act on it alone. "
    f"Only {int((ranked['n_compounds'] > 0).sum())} have a drug on the protein "
    "itself. The rest are the ones nobody has tried, which is the group this "
    "project is looking at.",
)

st.divider()

# --- Controls ----------------------------------------------------------------
st.subheader("Ranked targets")

how_many = st.slider("How many to show", 5, min(100, len(ranked)), min(20, len(ranked)))

undrugged_only = st.checkbox(
    "Only genes with no known drug",
    help="The genes nobody has developed a drug against, at either level. A "
    "high rank here is the project's actual claim: evidence without anyone "
    "having acted on it.",
)

no_drug = (ranked["n_compounds"] + ranked["n_compounds_complex"]) == 0
shown = ranked[no_drug] if undrugged_only else ranked

st.dataframe(
    shown.head(how_many)[
        [
            "rank",
            "symbol",
            "model_score",
            "overall_score",
            "baseline_rank",
            "genetic_score",
            "somatic_score",
            "expression_score",
            "n_compounds",
            "n_compounds_complex",
            "max_clinical_phase",
            "n_trials",
            "ensembl_id",
        ]
    ],
    width="stretch",
    hide_index=True,
)

st.info(
    "The score above comes from a placeholder weighted sum, not a trained model. "
    "`baseline_rank` is where Open Targets' own score would have put each gene — "
    "that is the ranking a real model has to beat."
)

st.warning(
    "**The last three columns are not inputs to the score.** `n_compounds`, "
    "`max_clinical_phase` and `n_trials` describe what the drug industry has "
    "already done about a gene. They are shown here as context, and they are "
    "what a future model will be asked to *predict* — so letting them influence "
    "the score would make the model grade its own homework.",
    icon="⚠️",
)

st.sidebar.markdown(
    "---\n**This tool supports research decisions and makes no clinical claim.** "
    "A highly ranked gene is not a proven drug target."
)
