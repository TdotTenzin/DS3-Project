"""ChEMBL: known drugs against a protein, and how far they got in development.

ChEMBL speaks UniProt accessions (like P01116), not Ensembl gene IDs, which is
why src/ids/ exists.

Getting from a gene to its drugs takes three hops, and it is worth knowing why
rather than treating it as magic:

  1. UniProt accession  ->  ChEMBL target IDs.
     One protein appears in ChEMBL several times: on its own ("SINGLE
     PROTEIN"), inside protein complexes, and inside protein families. Which
     of those count as evidence about *this* gene is a real judgement call,
     and getting it wrong in either direction distorts the headline result.

     We keep two separate counts rather than one, because the honest answer is
     that these are different kinds of evidence:

       direct   SINGLE PROTEIN entries. A drug recorded as acting on this
                protein, by itself. The strong form of the claim.

       complex  PROTEIN COMPLEX and PROTEIN COMPLEX GROUP entries. The drug
                acts on a machine this protein is part of. Gemcitabine is the
                example that matters here: ChEMBL files it against
                ribonucleotide reductase, the two-subunit enzyme, not against
                RRM1 alone. Counting it as "a drug for RRM1" overstates things;
                counting it as nothing at all hides the standard chemotherapy
                for pancreatic cancer. So it is counted, separately.

     PROTEIN FAMILY entries are always discarded: a drug filed against "RAS"
     is not evidence about KRAS specifically. So are PROTEIN-PROTEIN
     INTERACTION and CHIMERIC PROTEIN entries, which describe something other
     than this protein being drugged.

  2. ChEMBL target ID  ->  mechanisms.
     The `mechanism` table is the curated "this drug acts on this protein, and
     here is how" list. It is much smaller and much cleaner than the `activity`
     table, which holds every measurement anyone ever published.

  3. Molecule IDs  ->  names and development phase.
     We need the names to search ClinicalTrials.gov, which knows drug names and
     not gene IDs.

The roadmap warns that an unfiltered activity pull on a well-studied target
returns tens of thousands of rows. Using `mechanism` instead of `activity`, and
filtering at the request rather than afterwards, is how that is avoided here.

    python -m src.sources.chembl P01116

Max phase, in ChEMBL's numbering:
    0 = preclinical, no clinical trials recorded
    1, 2, 3 = clinical trial phases
    4 = approved for use in patients
"""

from __future__ import annotations

import json

from src.config import CHEMBL_BASE, CHEMBL_PAGE_LIMIT, SAMPLE_DIR, USE_SAMPLE_DATA
from src.sources import http
from src.sources.cache import read_cache, write_cache

SAMPLE_FILE = SAMPLE_DIR / "chembl_sample.json"

# ChEMBL's target_type values, sorted into what they mean for us.
DIRECT_TARGET_TYPES = {"SINGLE PROTEIN"}
COMPLEX_TARGET_TYPES = {"PROTEIN COMPLEX", "PROTEIN COMPLEX GROUP"}


def _to_phase(value) -> int:
    """ChEMBL writes the phase as 4, "4", "4.0" or null depending on the table.

    Turn all of those into a plain integer, and anything unparseable into 0.
    """
    if value is None:
        return 0
    try:
        return int(float(value))
    except (TypeError, ValueError):
        return 0


def fetch_chembl_targets(uniprot_id: str) -> list[dict]:
    """Step 1: every ChEMBL target entry that contains this protein."""
    request = {"endpoint": "target", "accession": uniprot_id}

    cached = read_cache("chembl", request)
    if cached is not None:
        return cached.get("targets", [])

    response = http.get(
        f"{CHEMBL_BASE}/target",
        params={
            "target_components__accession": uniprot_id,
            "format": "json",
            "limit": 50,
        },
    )
    data = response.json()
    write_cache("chembl", request, data)
    return data.get("targets", [])


def fetch_mechanisms(target_chembl_ids: list[str]) -> list[dict]:
    """Step 2: the curated drug-acts-on-protein records for these targets."""
    if not target_chembl_ids:
        return []

    joined = ",".join(sorted(target_chembl_ids))
    request = {"endpoint": "mechanism", "target_chembl_id__in": joined}

    cached = read_cache("chembl", request)
    if cached is not None:
        return cached.get("mechanisms", [])

    response = http.get(
        f"{CHEMBL_BASE}/mechanism",
        params={
            "target_chembl_id__in": joined,
            "format": "json",
            "limit": CHEMBL_PAGE_LIMIT,
        },
    )
    data = response.json()
    write_cache("chembl", request, data)
    return data.get("mechanisms", [])


def fetch_molecules(molecule_chembl_ids: list[str]) -> list[dict]:
    """Step 3: names and development phase for a batch of molecules.

    Asked for in one batched request rather than one request per molecule,
    which turns fifty calls into one.
    """
    if not molecule_chembl_ids:
        return []

    joined = ",".join(sorted(set(molecule_chembl_ids)))
    request = {"endpoint": "molecule", "molecule_chembl_id__in": joined}

    cached = read_cache("chembl", request)
    if cached is not None:
        return cached.get("molecules", [])

    response = http.get(
        f"{CHEMBL_BASE}/molecule",
        params={
            "molecule_chembl_id__in": joined,
            "format": "json",
            "limit": CHEMBL_PAGE_LIMIT,
            # Only the fields we use. Asking for less makes the reply far
            # smaller: a full molecule record includes its chemical structure.
            "only": "molecule_chembl_id,pref_name,max_phase",
        },
    )
    data = response.json()
    write_cache("chembl", request, data)
    return data.get("molecules", [])


def empty_summary(uniprot_id: str | None) -> dict:
    """What we return for a protein ChEMBL has never heard of. Zeros, not None.

    Returning the same shape every time means nothing downstream has to ask
    "did this work?" before using the answer.
    """
    return {
        "uniprot_id": uniprot_id,
        "chembl_target_ids": [],
        "chembl_complex_target_ids": [],
        "n_compounds": 0,
        "n_compounds_complex": 0,
        "max_clinical_phase": 0,
        "drug_names": [],
        "drug_names_complex": [],
        "compounds": [],
    }


def fetch_target_compounds(uniprot_id: str, use_sample: bool | None = None) -> dict:
    """All three hops at once: one protein in, a tidy summary out.

    Returns:
        {
          "uniprot_id":          "P01116",
          "chembl_target_ids":   ["CHEMBL2189121"],
          "n_compounds":         2,      # acting on this protein alone
          "n_compounds_complex": 0,      # acting on a complex containing it
          "max_clinical_phase":  4,      # furthest any of them reached
          "drug_names":          ["ADAGRASIB", "SOTORASIB"],
          "drug_names_complex":  [],
          "compounds":           [ {...one row per drug, with "evidence"...} ],
        }

    An empty-looking result is normal for an understudied protein, and is
    itself a useful signal: it is exactly the kind of gene this project claims
    to be looking for.

    `max_clinical_phase` spans both kinds, because the question it answers is
    "how far has anyone got with anything that hits this?". The two counts are
    kept apart so you can always see which kind of evidence it rests on.
    """
    if use_sample is None:
        use_sample = USE_SAMPLE_DATA

    if use_sample:
        snapshot = json.loads(SAMPLE_FILE.read_text())
        return snapshot.get(uniprot_id, empty_summary(uniprot_id))

    if not uniprot_id:
        return empty_summary(uniprot_id)

    # Hop 1: sort this protein's ChEMBL entries into direct and complex.
    # Anything else (families, protein-protein interactions) is discarded.
    targets = [
        t for t in fetch_chembl_targets(uniprot_id) if t.get("organism") == "Homo sapiens"
    ]
    direct_ids = [
        t["target_chembl_id"] for t in targets if t.get("target_type") in DIRECT_TARGET_TYPES
    ]
    complex_ids = [
        t["target_chembl_id"] for t in targets if t.get("target_type") in COMPLEX_TARGET_TYPES
    ]
    if not direct_ids and not complex_ids:
        return empty_summary(uniprot_id)

    # Hops 2 and 3, run once for each kind of evidence.
    direct = _compounds_for(direct_ids, "direct")
    complexed = _compounds_for(complex_ids, "complex")

    # A drug can be filed both ways. The stronger claim wins, so it is counted
    # as direct and does not appear in the complex list as well.
    for molecule_id in direct:
        complexed.pop(molecule_id, None)

    everything = list(direct.values()) + list(complexed.values())

    return {
        "uniprot_id": uniprot_id,
        "chembl_target_ids": direct_ids,
        "chembl_complex_target_ids": complex_ids,
        "n_compounds": len(direct),
        "n_compounds_complex": len(complexed),
        "max_clinical_phase": max((c["max_phase"] for c in everything), default=0),
        "drug_names": sorted({c["name"] for c in direct.values() if c["name"]}),
        "drug_names_complex": sorted({c["name"] for c in complexed.values() if c["name"]}),
        "compounds": everything,
    }


def _compounds_for(target_chembl_ids: list[str], evidence: str) -> dict[str, dict]:
    """Mechanisms and molecule names for a set of ChEMBL targets, keyed by drug.

    Keyed by molecule ID because one drug can act on a protein in more than
    one recorded way, which would otherwise let it be counted twice.
    """
    if not target_chembl_ids:
        return {}

    mechanisms = fetch_mechanisms(target_chembl_ids)
    molecule_ids = [m["molecule_chembl_id"] for m in mechanisms if m.get("molecule_chembl_id")]

    molecules = fetch_molecules(molecule_ids)
    names = {m["molecule_chembl_id"]: m.get("pref_name") for m in molecules}
    phases = {m["molecule_chembl_id"]: _to_phase(m.get("max_phase")) for m in molecules}

    compounds: dict[str, dict] = {}
    for mechanism in mechanisms:
        molecule_id = mechanism.get("molecule_chembl_id")
        if not molecule_id or molecule_id in compounds:
            continue
        compounds[molecule_id] = {
            "molecule_chembl_id": molecule_id,
            "name": names.get(molecule_id),
            "max_phase": max(_to_phase(mechanism.get("max_phase")), phases.get(molecule_id, 0)),
            "action_type": mechanism.get("action_type"),
            "mechanism_of_action": mechanism.get("mechanism_of_action"),
            "evidence": evidence,
        }
    return compounds


if __name__ == "__main__":
    import sys

    accession = sys.argv[1] if len(sys.argv) > 1 else "P01116"
    summary = fetch_target_compounds(accession)

    print(
        f"{accession}: {summary['n_compounds']} direct, "
        f"{summary['n_compounds_complex']} via a complex, "
        f"max phase {summary['max_clinical_phase']}"
    )
    for compound in summary["compounds"][:15]:
        print(
            f"  {str(compound['name']):<28} phase {compound['max_phase']:<2} "
            f"{compound['evidence']:<8} {compound['action_type']}"
        )
