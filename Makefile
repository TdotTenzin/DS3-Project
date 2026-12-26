# A Makefile is just a list of named shortcuts for longer commands.
# You type "make data" and it runs the line underneath "data:".
#
# Important: the indented lines below MUST start with a real TAB character,
# not spaces. If you ever edit this file and get "missing separator", that is why.

PY := python

.PHONY: help data features train app test lint all clean snapshot offline

help:                ## Show this list of commands
	@grep -E '^[a-z]+:.*?##' $(MAKEFILE_LIST) | sed 's/:.*##/\t/'

data:                ## Step 1: collect raw data into data/raw/
	$(PY) -m src.sources.collect

features:            ## Step 2: build the tidy gene table in data/processed/
	$(PY) -m src.features.build_table

train:               ## Step 3: score and rank the targets
	$(PY) -m src.model.train

app:                 ## Step 4: open the dashboard
	streamlit run src/app/Home.py

all: data features train   ## Run steps 1-3 in order

test:                ## Run the small correctness checks
	pytest -q

lint:                ## Check code style
	ruff check src tests

clean:               ## Delete generated files (keeps your raw downloads)
	rm -rf data/processed/*.parquet data/processed/*.json

snapshot:            ## Refresh the offline copies in data/raw/sample/ from the live APIs
	$(PY) -m src.sources.snapshot

offline:             ## Run steps 1-3 with no internet, from the saved snapshots
	BIOINTEL_SAMPLE_DATA=1 $(PY) -m src.sources.collect
	BIOINTEL_SAMPLE_DATA=1 $(PY) -m src.features.build_table
	BIOINTEL_SAMPLE_DATA=1 $(PY) -m src.model.train
