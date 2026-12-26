"""Step 3 of the pipeline: score and rank the targets.  (`make train`)

Right now this is deliberately a DUMMY model: it ranks genes by a weighted sum
of the evidence columns. That is on purpose. It makes the whole pipeline run end
to end so you can see the shape of the thing, and it gives you the honest
baseline you have to beat later.

When you replace it with real machine learning (phase 3), the roadmap's advice:
  - Start with logistic regression. Interpretable, and done in an afternoon.
  - Your benchmark is NOT random guessing. It is "sort by overall_score and take
    the top 20". If your model cannot beat that, say so plainly.
  - Never report plain accuracy. With ~50 positives in ~20,000 genes, predicting
    "no" for everything scores 99.7%. Report precision@20 and PR-AUC instead.
  - Your negatives are not really negatives: unlabelled genes include the targets
    nobody has tried yet, which is exactly what you claim to be finding.
"""

from __future__ import annotations

import json

import pandas as pd

from src.config import FEATURE_TABLE, RANDOM_SEED, RANKED_TABLE, ensure_dirs
from src.features.build_table import FEATURE_COLUMNS

# A transparent, defensible starting point. Genetic evidence is weighted highest
# because it is the channel most predictive of clinical success in the
# literature. Write any change to these weights in docs/decisions.md.
DUMMY_WEIGHTS = {
    "genetic_score": 0.30,
    "somatic_score": 0.20,
    "expression_score": 0.15,
    "pathway_score": 0.15,
    "animal_score": 0.10,
    "literature_score": 0.10,
}


def score(table: pd.DataFrame) -> pd.DataFrame:
    """Add a `model_score` column and a `rank` column, best first."""
    ranked = table.copy()

    ranked["model_score"] = sum(
        ranked[column].fillna(0.0) * weight for column, weight in DUMMY_WEIGHTS.items()
    )

    ranked = ranked.sort_values("model_score", ascending=False).reset_index(drop=True)
    ranked["rank"] = range(1, len(ranked) + 1)

    # The baseline you must beat: Open Targets' own overall score.
    ranked["baseline_rank"] = (
        ranked["overall_score"].rank(ascending=False, method="first").astype(int)
    )
    return ranked


def main() -> None:
    ensure_dirs()

    if not FEATURE_TABLE.exists():
        raise SystemExit("No feature table yet. Run:  make data && make features")

    table = pd.read_parquet(FEATURE_TABLE)
    ranked = score(table)
    ranked.to_parquet(RANKED_TABLE, index=False)

    # Provenance: what produced this ranking, so the viva question has an answer.
    RANKED_TABLE.with_suffix(".meta.json").write_text(
        json.dumps(
            {
                "model": "weighted sum of evidence channels (placeholder)",
                "weights": DUMMY_WEIGHTS,
                "features_used": FEATURE_COLUMNS,
                "random_seed": RANDOM_SEED,
                "n_genes": len(ranked),
            },
            indent=2,
        )
    )

    print(f"Ranked {len(ranked)} genes. Top 10:\n")
    for _, row in ranked.head(10).iterrows():
        print(f"  {row['rank']:>3}. {row['symbol']:<10} {row['model_score']:.3f}")
    print("\nNext:  make app")


if __name__ == "__main__":
    main()
