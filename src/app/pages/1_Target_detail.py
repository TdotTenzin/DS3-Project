"""One gene at a time: its evidence breakdown and your team's written notes.

Streamlit turns every file in this `pages/` folder into a tab in the sidebar,
automatically. The number at the start of the filename sets the order.
"""

from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[3]))

import pandas as pd  # noqa: E402
import streamlit as st  # noqa: E402

from src.config import RANKED_TABLE, TARGET_NOTES  # noqa: E402
from src.features.build_table import FEATURE_COLUMNS  # noqa: E402

st.set_page_config(page_title="Target detail", page_icon="🔬", layout="wide")
st.title("Target detail")

if not RANKED_TABLE.exists():
    st.warning("No ranking yet. Run `make data && make features && make train` first.")
    st.stop()

ranked = pd.read_parquet(RANKED_TABLE)

symbol = st.selectbox("Choose a gene", ranked["symbol"].tolist())
row = ranked[ranked["symbol"] == symbol].iloc[0]

left, right = st.columns([1, 1])

with left:
    st.metric("Rank", int(row["rank"]))
    st.write(f"**Ensembl ID:** `{row['ensembl_id']}`")
    st.write(f"**UniProt:** `{row['uniprot_id'] or 'not mapped'}`")
    st.markdown(
        f"[Open Targets](https://platform.opentargets.org/target/{row['ensembl_id']}) · "
        f"[GeneCards](https://www.genecards.org/cgi-bin/carddisp.pl?gene={symbol})"
    )

with right:
    st.write("**Evidence breakdown**")
    st.bar_chart(pd.Series({c: row[c] for c in FEATURE_COLUMNS}))
    st.caption("These six channels are the only things the score is built from.")

st.divider()

# --- What the drug industry has already done about this gene ----------------
# Kept visually apart from the evidence above, because mixing the two is the
# mistake the whole project design is arranged to avoid.
st.subheader("Known drugs and trials")
st.caption(
    "Context, not evidence. None of this feeds the score — it is what a future "
    "model would be asked to predict."
)

direct_col, complex_col, phase_col, trials_col = st.columns(4)
direct_col.metric(
    "Drugs on this protein",
    int(row["n_compounds"]),
    help="Recorded in ChEMBL as acting on this protein by itself.",
)
complex_col.metric(
    "Drugs on a complex",
    int(row["n_compounds_complex"]),
    help="Acting on a larger machine this protein is part of. Weaker evidence "
    "that *this* protein is the target, which is why it is counted separately.",
)
phase_col.metric("Furthest phase reached", int(row["max_clinical_phase"]))
trials_col.metric("Matching trials", int(row["n_trials"]))

names = str(row.get("drug_names") or "")
complex_names = str(row.get("drug_names_complex") or "")

if names:
    st.write(f"**Drugs acting on this protein:** {names}")

if complex_names:
    st.write(f"**Drugs acting on a complex containing it:** {complex_names}")
    st.caption(
        "These are shared with the other subunits of the same complex, so they "
        "do not distinguish this protein from its partners."
    )

if not names and not complex_names:
    st.info(
        "No drug in ChEMBL acts on this protein, at either level. That is not a "
        "gap in the data: it is the signal. A gene with strong evidence and no "
        "drug is exactly what this project is looking for.",
        icon="🔍",
    )

st.divider()

# --- Your teammates' contribution, read straight from a spreadsheet ----------
st.subheader("Biological interpretation")
st.caption(f"Edited by the team in `{TARGET_NOTES.name}` — no Python required.")

if TARGET_NOTES.exists():
    notes = pd.read_csv(TARGET_NOTES)
    match = notes[notes["symbol"] == symbol]
    if len(match) and str(match.iloc[0]["note"]).strip():
        st.write(match.iloc[0]["note"])
    else:
        st.write("_No note written for this gene yet._")
else:
    st.write("_Curation file not found._")
