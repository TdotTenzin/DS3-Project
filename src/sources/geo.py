"""NCBI GEO: methylation and gene-expression datasets.

Deliberately left as a stub. The roadmap is explicit that GEO is the one source
with no clean API and the most parsing work per dataset, so you add it only
once your biologists name a specific accession (a code like GSE49149).

When that happens:
  1. Put the accession in src/config.py.
  2. Download the "series matrix" file for it.
  3. Write parse_series_matrix() below, one dataset at a time.
  4. Get the biologists to check your tumour / normal sample labels BEFORE you
     compute anything. Mislabelled samples produce confident, wrong results.
"""

from __future__ import annotations

from pathlib import Path

import pandas as pd


def parse_series_matrix(path: Path) -> pd.DataFrame:
    """Read a GEO series matrix file into a table. Not written yet."""
    raise NotImplementedError(
        "GEO parsing is deliberately deferred until the team names an accession. "
        "See the comments at the top of src/sources/geo.py."
    )
