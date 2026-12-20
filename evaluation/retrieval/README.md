# Retrieval evaluation set

One JSON object per line in `*.jsonl` files, e.g.

    {"id": "refund-window", "query": "How long do I have to request a refund?", "relevant": [{"source_path": "refund-policy.md"}], "tags": ["refund"]}
    {"id": "off-topic-1", "query": "What is the capital of France?", "relevant": [], "tags": ["unanswerable"]}

- Labels must be written by a person who read the corpus. Model-generated labels are not ground truth.
- `relevant: []` marks an unanswerable query; it is excluded from recall/MRR/nDCG and reported via the top-1 score distribution.
- Recommended size (SDD D1): at least 50 answerable and 10 unanswerable queries. `starter.jsonl` is a small starter set written together with the sample corpus in `knowledge/`; replace both with your real policies and human-reviewed labels before drawing conclusions.
- Run against a built, active generation: `python -m app.rag.evaluation.retrieval evaluation/retrieval/<file>.jsonl`
- Reports land in `evaluation/reports/` (git-ignored; commit a summary only).
