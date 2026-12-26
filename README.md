# BioIntel AI

An AI-assisted platform for prioritising therapeutic targets for one disease,
built from free public data (Open Targets, ChEMBL, ClinicalTrials.gov, GEO).

**The pipeline runs on real data.** Every number in the dashboard comes from a
live call to Open Targets, ChEMBL or ClinicalTrials.gov. The model on top of it
is still a placeholder weighted sum, and the dashboard says so.

> This tool supports research decisions. It makes no clinical claim: a highly
> ranked gene is not a proven drug target.

## New here? Read `SETUP.md` first

`SETUP.md` walks through installing Python and running this, step by step,
assuming no prior experience.

## The four commands

Run these from inside the project folder, in order:

| Command | What it does |
|---|---|
| `make data` | Downloads raw data from the public databases into `data/raw/` |
| `make features` | Turns raw data into one tidy table in `data/processed/` |
| `make train` | Scores and ranks the genes, saves the ranking |
| `make app` | Opens the dashboard in your web browser |

Two more, for when you have no internet:

| Command | What it does |
|---|---|
| `make snapshot` | Saves today's real API answers into `data/raw/sample/` |
| `make offline` | Runs steps 1–3 from those saved answers, no internet needed |

The snapshots are genuine saved responses, not invented numbers, so an offline
run gives the same ranking as a live one. Useful on a train, and useful five
minutes before a presentation when you do not want your demo to depend on
somebody else's server being up.

A first live run takes about a minute, because it asks ChEMBL and
ClinicalTrials.gov about each gene in turn. Every answer is cached in
`data/raw/`, so the second run takes seconds.

## Which disease

Pancreatic cancer, **provisionally** — the team has not chosen between research
directions A, B and C. It is three values in `src/config.py`. To switch:

```
python -m src.sources.opentargets "type 2 diabetes"   # find the disease ID
# paste it into DISEASE_ID in src/config.py, then:
make all
```

## What each folder is for

```
biointel/
  src/              All the code.
    config.py       Settings: which disease, where files live.
    sources/        One file per database. Fetches and caches raw data.
    ids/            Translating between gene naming systems.
    features/       Builds the one big table everything else reads.
    model/          Scores and ranks the targets.
    app/            The Streamlit dashboard.
  data/
    raw/            Untouched downloads. Not in git.
    processed/      Tidy tables the app reads. In git.
    curation/       CSVs your teammates edit by hand. In git.
  notebooks/        Scratch exploration. Never imported by the code.
  tests/            Small checks that the joins are not silently broken.
  docs/             Decisions log and methods notes.
```

## The one rule

`src/app/` only ever reads from `data/processed/`. It never calls an API and
never imports from `src/sources/`. That is what stops a slow server from
breaking your demo.

## Division of work

Your teammates do not need to touch Python. Their entry point is
`data/curation/target_notes.csv` — a spreadsheet they can open in Excel or
Google Sheets, fill in, and hand back. The dashboard reads it directly.
