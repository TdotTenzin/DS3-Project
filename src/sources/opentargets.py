"""Open Targets: which genes are associated with a disease, and how strongly.

This is the backbone of the project. Open Targets speaks Ensembl gene IDs
(like ENSG00000141510) and EFO disease IDs (like EFO_0002618).

Run this file on its own to test it:
    python -m src.sources.opentargets
"""

from __future__ import annotations

import json

from src.config import OPENTARGETS_GRAPHQL, SAMPLE_DIR, TOP_N_TARGETS, USE_SAMPLE_DATA
from src.sources import http
from src.sources.cache import read_cache, write_cache

# Finding the ID for a disease by typing its name.
SEARCH_QUERY = """
query DiseaseSearch($queryString: String!) {
  search(queryString: $queryString, entityNames: ["disease"], page: {index: 0, size: 15}) {
    hits { id name description }
  }
}
"""

# A GraphQL query is just a text description of the fields you want back.
# $efoId and $size are placeholders we fill in below.
ASSOCIATED_TARGETS_QUERY = """
query AssociatedTargets($efoId: String!, $size: Int!) {
  disease(efoId: $efoId) {
    id
    name
    associatedTargets(page: {index: 0, size: $size}) {
      count
      rows {
        score
        target {
          id
          approvedSymbol
          approvedName
          biotype
          proteinIds { id source }
        }
        datatypeScores { id score }
      }
    }
  }
}
"""


def fetch_associated_targets(
    disease_id: str,
    size: int = TOP_N_TARGETS,
    use_sample: bool | None = None,
) -> dict:
    """Get the top `size` genes associated with `disease_id`.

    Returns the raw JSON exactly as Open Targets sends it. Parsing happens
    later, in src/features/, so that the raw file on disk is always faithful.
    """
    if use_sample is None:
        use_sample = USE_SAMPLE_DATA

    if use_sample:
        # Prototype mode: read the fake response that ships with the repo.
        return json.loads((SAMPLE_DIR / "opentargets_sample.json").read_text())

    request = {"query": "associatedTargets", "efoId": disease_id, "size": size}

    cached = read_cache("opentargets", request)
    if cached is not None:
        return cached

    response = http.post(
        OPENTARGETS_GRAPHQL,
        json={
            "query": ASSOCIATED_TARGETS_QUERY,
            "variables": {"efoId": disease_id, "size": size},
        },
    )
    data = response.json()

    # GraphQL answers "200 OK" even when it refuses the question, so a healthy
    # status code is not proof of success. Check the body too.
    if data.get("errors"):
        raise RuntimeError(f"Open Targets rejected the query: {data['errors']}")

    if data.get("data", {}).get("disease") is None:
        raise RuntimeError(
            f"Open Targets has no disease with ID '{disease_id}'. "
            f"Find the right one with:  python -m src.sources.opentargets \"<disease name>\""
        )

    write_cache("opentargets", request, data)
    return data


def search_diseases(query_string: str) -> list[dict]:
    """Look up disease IDs by typing a name. Always live; it is one small call.

    Use this before changing DISEASE_ID in src/config.py, so you paste an ID
    that actually exists rather than one copied from an old tutorial.
    """
    response = http.post(
        OPENTARGETS_GRAPHQL,
        json={"query": SEARCH_QUERY, "variables": {"queryString": query_string}},
    )
    return response.json()["data"]["search"]["hits"]


if __name__ == "__main__":
    import sys

    if len(sys.argv) > 1:
        # Search mode:  python -m src.sources.opentargets "type 2 diabetes"
        term = " ".join(sys.argv[1:])
        print(f'Diseases matching "{term}":\n')
        for hit in search_diseases(term):
            print(f"  {hit['id']:<18} {hit['name']}")
        print("\nPaste the ID you want into DISEASE_ID in src/config.py.")
    else:
        from src.config import DISEASE_ID

        result = fetch_associated_targets(DISEASE_ID)
        disease = result["data"]["disease"]
        rows = disease["associatedTargets"]["rows"]
        total = disease["associatedTargets"]["count"]
        print(f"{disease['name']}: {len(rows)} of {total} associated targets returned")
        for row in rows[:5]:
            print(f"  {row['target']['approvedSymbol']:10s} score={row['score']:.3f}")
