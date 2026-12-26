# Decisions log

Every choice that someone could reasonably question, with the date and the
reason. Add a line whenever you decide something; this file writes most of your
methods section for you, and answers "why did you do it that way?" in the viva.

Newest at the top.

---

## 2026-12-25 — Project scaffolding created

**What:** Repo structure, pinned environment, Makefile, cached API clients,
gene identifier mapping with tests, Streamlit dashboard running end to end.

**Why:** All three research directions (A, B, C) need the same machinery, so the
disease is a configuration value rather than an architectural choice. Building
the skeleton now is not wasted work under any of them.

---

## 2026-12-25 — Ensembl gene ID chosen as the primary key

**What:** `ensembl_id` is the single key every table joins on.

**Why:** Open Targets, the backbone source, speaks Ensembl natively. Gene
symbols get renamed between annotation versions and are unsafe as keys.

---

## 2026-12-25 — Default disease corrected to MONDO_0005192

**What:** `DISEASE_ID` changed from `EFO_0002618` to `MONDO_0005192`
("exocrine pancreatic carcinoma"), and `DISEASE_TRIALS_QUERY` added.

**Why:** `EFO_0002618` returns `null` from the Open Targets API today. Open
Targets has moved to MONDO identifiers for most cancers, and the EFO ID in
older tutorials no longer resolves. This was invisible in sample mode, because
the sample file had the old ID baked into it and nothing ever checked.

Two guards added so it cannot happen quietly again: the client now raises a
clear error when a disease ID returns nothing, and `python -m
src.sources.opentargets "<name>"` looks up the current ID for any disease.

`DISEASE_TRIALS_QUERY` is separate because ClinicalTrials.gov takes free text,
not ontology IDs, and "pancreatic cancer" finds trials that the formal name
"exocrine pancreatic carcinoma" misses.

**Still open:** the team has not yet chosen between directions A, B and C. The
disease remains provisional, and the dashboard says so on every page.

---

## 2026-12-25 — Real API pulls replace the invented sample data

**What:** The ChEMBL and ClinicalTrials.gov clients were rewritten to fetch
real per-gene data, and `data/raw/sample/` now holds genuine saved API
responses instead of made-up numbers.

**Why:** The old ChEMBL client took a UniProt accession as an argument and then
ignored it, returning the same first 50 unfiltered mechanism records whatever
it was asked about. It was scaffolding and it did its job, but the failure mode
was dangerous: plausible-looking numbers, identical for every gene, with
nothing to signal that anything was wrong.

The gene-to-drug chain is now: UniProt accession → ChEMBL target (SINGLE
PROTEIN entries only) → curated `mechanism` records → molecule names → trials
naming those drugs. Each hop is a separate cached call, so a failure is
visible rather than silent.

**The one real judgement call:** drugs recorded against a protein *family* or a
protein-protein complex are discarded, so a compound filed against "RAS" does
not count as evidence about KRAS. This undercounts rather than overcounts.

**Checked:** the result is recognisably correct. KRAS returns adagrasib and
sotorasib, CDK6 returns ribociclib and abemaciclib, and BRCA2 correctly returns
nothing, because PARP inhibitors target PARP and not BRCA2 itself.

---

## 2026-12-25 — Sample data kept, but as real snapshots

**What:** `make snapshot` saves live API responses into `data/raw/sample/`;
`make offline` and the test suite run from them. Verified to produce a table
identical to a live run.

**Why:** The offline mode was worth keeping — demos fail when someone else's
server is down, and a test suite that calls the internet cries wolf. What was
not worth keeping was inventing the data. Snapshots give the same robustness
with none of the risk of a fabricated number reaching a slide, and they freeze
a citable copy so a figure in the write-up can still be checked next year.

---

## 2026-12-25 — Open Targets' `clinical` channel kept out of the features

**What:** `clinical_score` is parsed into the table but listed in
`LABEL_SOURCE_COLUMNS`, never in `FEATURE_COLUMNS`. A test enforces it.

**Why:** Found when the real data arrived: Open Targets publishes an evidence
channel called `clinical` that is derived from known drugs, and it arrives in
the same list as the six genuine evidence channels, looking exactly like them.
Twenty-one of the top fifty genes have one. Sweeping it in with the others
would have been the circularity this project is designed to avoid, wearing a
convincing disguise, and the resulting model would have scored well and meant
nothing.

---

## 2026-12-25 — Drug-derived evidence excluded from model features

**What:** `FEATURE_COLUMNS` and `LABEL_SOURCE_COLUMNS` in
`src/features/build_table.py` are disjoint, and a test enforces it.

**Why:** Avoids circularity. Training on "has a known drug" to predict "is a
good target" produces an impressive number that means nothing.

---

## Template for new entries

```
## YYYY-MM-DD — One-line summary

**What:** the decision.

**Why:** the reason.

**Open:** anything still undecided.
```
