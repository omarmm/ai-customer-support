# Retrieval Evaluation — SDD

**Status: APPROVED by the project owner on 2026-12-17 with all recommended defaults; implemented on the cumulative branch (see `specs/project-state.md` for deviations and verification status).**
**Depends on:** Retrieval V1 (approved R-4/R-7: thresholds and reranking only after evidence).

## 1. Purpose
Produce evidence about retrieval quality so threshold/reranker/hybrid decisions are made from data, not intuition.

## 2. Evaluation set
- Version-controlled JSONL under `evaluation/retrieval/`: `{id, query, relevant: [{document_id|source_path, optional chunk range}], tags}`.
- Labels are human-written. Model-generated labels are not ground truth.
- Each set records the corpus content identity it was labeled against (document IDs); stale entries are reported, not silently scored.

## 3. Metrics (dense baseline)
Recall@k for k ∈ {1,3,5,10}, MRR, nDCG@10, empty-result rate, and a score-distribution summary (relevant vs non-relevant) to inform any future threshold. Latency percentiles (p50/p95) per stage from Retrieval events.

## 4. Runner
An offline CLI (`python -m app.rag.evaluation.retrieval`) run against a **named generation**; it records generation ID, embedding config ID, chunking config ID, retrieval limit, date, and git SHA in the report. Reports are JSON + Markdown, deterministic given identical inputs. It never mutates aliases or collections.

## 5. Acceptance
No metric gates a release in V1; this SDD delivers measurement only. Any threshold/reranker proposal must cite a report produced by this runner.

## 6. Testing
Metric functions against hand-computed fixtures (ties, empty relevant sets, k larger than results); runner against fake retrieval; stale-label reporting; determinism.

## 7. Decisions needed
- **D1** Who writes the initial labeled set and its minimum size. Recommended ≥50 queries covering policy questions the knowledge corpus actually answers, plus ≥10 unanswerable queries.
- **D2** Report storage location (recommended `evaluation/reports/`, git-ignored except a summary).
