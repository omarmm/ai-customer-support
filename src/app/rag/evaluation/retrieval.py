"""Offline retrieval evaluation (specs/rag/retrieval-evaluation.md).

Measurement only: no metric gates anything, and the runner never mutates
aliases or collections. Labels are human-written; relevance is matched on
``document_id`` or ``source_path``.

    python -m app.rag.evaluation.retrieval DATASET.jsonl --out evaluation/reports
"""

from __future__ import annotations

import argparse
import asyncio
import json
import math
import statistics
import subprocess
import sys
from dataclasses import dataclass, field
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Protocol, Sequence

from app.rag.retrieval.contracts import RetrievalCandidate, RetrievalRequest, RetrievalResult
from app.rag.retrieval.exceptions import RetrievalError

KS = (1, 3, 5, 10)


@dataclass(frozen=True)
class RelevantRef:
    document_id: str | None = None
    source_path: str | None = None

    def __post_init__(self) -> None:
        if not self.document_id and not self.source_path:
            raise ValueError("a relevant reference needs document_id or source_path")

    def matches(self, candidate: RetrievalCandidate) -> bool:
        return (
            (self.document_id is not None and candidate.document_id == self.document_id)
            or (self.source_path is not None and candidate.source_path == self.source_path)
        )


@dataclass(frozen=True)
class EvalCase:
    id: str
    query: str
    relevant: tuple[RelevantRef, ...] = ()
    tags: tuple[str, ...] = ()


def load_dataset(path: Path) -> list[EvalCase]:
    cases: list[EvalCase] = []
    seen: set[str] = set()
    for number, line in enumerate(path.read_text(encoding="utf-8").splitlines(), 1):
        if not line.strip():
            continue
        try:
            raw = json.loads(line)
            case = EvalCase(
                id=str(raw["id"]),
                query=str(raw["query"]),
                relevant=tuple(RelevantRef(**ref) for ref in raw.get("relevant", [])),
                tags=tuple(raw.get("tags", [])),
            )
        except (KeyError, TypeError, ValueError) as exc:
            raise ValueError(f"{path}:{number}: invalid evaluation case") from exc
        if case.id in seen:
            raise ValueError(f"{path}:{number}: duplicate case id {case.id!r}")
        seen.add(case.id)
        cases.append(case)
    return cases


def _relevance(case: EvalCase, results: Sequence[RetrievalCandidate]) -> list[bool]:
    return [any(ref.matches(c) for ref in case.relevant) for c in results]


def recall_at_k(case: EvalCase, results: Sequence[RetrievalCandidate], k: int) -> float:
    """Fraction of distinct relevant references found within the top k."""

    if not case.relevant:
        raise ValueError("recall is undefined without relevant references")
    top = results[:k]
    found = sum(1 for ref in case.relevant if any(ref.matches(c) for c in top))
    return found / len(case.relevant)


def reciprocal_rank(case: EvalCase, results: Sequence[RetrievalCandidate]) -> float:
    for rank, hit in enumerate(_relevance(case, results), 1):
        if hit:
            return 1.0 / rank
    return 0.0


def ndcg_at_k(case: EvalCase, results: Sequence[RetrievalCandidate], k: int) -> float:
    """Binary-gain nDCG. The ideal ranking has min(k, |relevant refs|) hits."""

    gains = _relevance(case, results)[:k]
    dcg = sum(1.0 / math.log2(i + 2) for i, hit in enumerate(gains) if hit)
    ideal_hits = min(k, len(case.relevant))
    ideal = sum(1.0 / math.log2(i + 2) for i in range(ideal_hits))
    return dcg / ideal if ideal else 0.0


def _percentile(values: list[float], fraction: float) -> float | None:
    if not values:
        return None
    ordered = sorted(values)
    index = min(len(ordered) - 1, max(0, math.ceil(fraction * len(ordered)) - 1))
    return ordered[index]


def _summary(values: list[float]) -> dict[str, float | None]:
    return {
        "count": len(values),
        "mean": statistics.fmean(values) if values else None,
        "min": min(values) if values else None,
        "max": max(values) if values else None,
    }


class Retriever(Protocol):
    async def retrieve(
        self, request: RetrievalRequest, *, correlation_id: str | None = None
    ) -> RetrievalResult: ...


@dataclass
class _Tally:
    recall: dict[int, list[float]] = field(default_factory=lambda: {k: [] for k in KS})
    rr: list[float] = field(default_factory=list)
    ndcg: list[float] = field(default_factory=list)
    relevant_scores: list[float] = field(default_factory=list)
    other_scores: list[float] = field(default_factory=list)
    unanswerable_top: list[float] = field(default_factory=list)
    empty: int = 0
    failures: list[dict[str, str]] = field(default_factory=list)
    generation_ids: set[str] = field(default_factory=set)


async def evaluate(
    retriever: Retriever, cases: Sequence[EvalCase], *, limit: int = 10
) -> dict[str, Any]:
    """Run every case; failures are recorded, never silently scored as zero."""

    tally = _Tally()
    answerable = [c for c in cases if c.relevant]
    for case in cases:
        try:
            result = await retriever.retrieve(
                RetrievalRequest(case.query, limit=limit), correlation_id=f"eval-{case.id}"
            )
        except RetrievalError as exc:
            tally.failures.append({"case_id": case.id, "error_code": exc.code})
            continue
        tally.generation_ids.add(result.active_generation_id)
        if not result.results:
            tally.empty += 1
        if not case.relevant:
            if result.results:
                tally.unanswerable_top.append(result.results[0].score)
            continue
        for k in KS:
            tally.recall[k].append(recall_at_k(case, result.results, k))
        tally.rr.append(reciprocal_rank(case, result.results))
        tally.ndcg.append(ndcg_at_k(case, result.results, 10))
        for candidate, hit in zip(result.results, _relevance(case, result.results)):
            (tally.relevant_scores if hit else tally.other_scores).append(candidate.score)

    scored = len(tally.rr)
    return {
        "cases_total": len(cases),
        "cases_answerable": len(answerable),
        "cases_unanswerable": len(cases) - len(answerable),
        "cases_scored": scored,
        "cases_failed": len(tally.failures),
        "failures": tally.failures,
        "generation_ids": sorted(tally.generation_ids),
        "limit": limit,
        "metrics": {
            **{f"recall@{k}": _mean(tally.recall[k]) for k in KS},
            "mrr": _mean(tally.rr),
            "ndcg@10": _mean(tally.ndcg),
            "empty_result_rate": (tally.empty / (len(cases) - len(tally.failures)))
            if len(cases) > len(tally.failures)
            else None,
        },
        "score_distribution": {
            "relevant": _summary(tally.relevant_scores),
            "non_relevant": _summary(tally.other_scores),
            "unanswerable_top1": _summary(tally.unanswerable_top),
        },
    }


def _mean(values: list[float]) -> float | None:
    return statistics.fmean(values) if values else None


def render_markdown(report: dict[str, Any]) -> str:
    lines = [
        "# Retrieval evaluation report",
        "",
        f"- Date: {report['meta']['date']}",
        f"- Git SHA: {report['meta'].get('git_sha')}",
        f"- Generation(s): {', '.join(report['generation_ids']) or 'n/a'}",
        f"- Cases: {report['cases_total']} (answerable {report['cases_answerable']}, "
        f"unanswerable {report['cases_unanswerable']}, failed {report['cases_failed']})",
        "",
        "| Metric | Value |",
        "| --- | --- |",
    ]
    for name, value in report["metrics"].items():
        lines.append(f"| {name} | {'n/a' if value is None else f'{value:.4f}'} |")
    return "\n".join(lines) + "\n"


def _git_sha() -> str | None:
    try:
        return subprocess.run(
            ["git", "rev-parse", "HEAD"], capture_output=True, text=True, check=True
        ).stdout.strip()
    except (OSError, subprocess.CalledProcessError):
        return None


async def _run(args: argparse.Namespace) -> int:
    from app.core.config import get_settings
    from app.rag.embeddings.composition import build_embedding_service
    from app.rag.retrieval.composition import build_retrieval_service
    from app.rag.vector_storage.composition import build_vector_store

    settings = get_settings()
    embedding = build_embedding_service(settings)
    store = build_vector_store(settings)
    service = build_retrieval_service(settings, embedding, store)
    cases = load_dataset(Path(args.dataset))
    report = await evaluate(service, cases, limit=args.limit)
    report["meta"] = {
        "date": datetime.now(timezone.utc).isoformat(),
        "git_sha": _git_sha(),
        "dataset": str(args.dataset),
    }
    out = Path(args.out)
    out.mkdir(parents=True, exist_ok=True)
    stamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    (out / f"retrieval-{stamp}.json").write_text(json.dumps(report, indent=2, sort_keys=True))
    (out / f"retrieval-{stamp}.md").write_text(render_markdown(report))
    print(render_markdown(report))
    return 1 if report["cases_failed"] else 0


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Offline retrieval evaluation (read-only).")
    parser.add_argument("dataset")
    parser.add_argument("--out", default="evaluation/reports")
    parser.add_argument("--limit", type=int, default=10)
    return asyncio.run(_run(parser.parse_args(argv)))


if __name__ == "__main__":
    sys.exit(main())
