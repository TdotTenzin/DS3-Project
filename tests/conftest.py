"""Settings that apply to every test.

pytest loads this file before it loads any test, which is what makes the line
below work: it is set before `src.config` is imported and reads it.

Tests run against the saved snapshots in data/raw/sample/, never the live
APIs. Two reasons:

  - Speed. The whole suite finishes in about a second, so you actually run it.
  - Honesty about failure. A test that calls the internet fails when EBI is
    having a bad morning, and a suite that cries wolf stops being read.

Those snapshots are real saved API responses, not invented numbers, so this
costs nothing in realism. Refresh them with:  make snapshot
"""

from __future__ import annotations

import os

os.environ.setdefault("BIOINTEL_SAMPLE_DATA", "1")
