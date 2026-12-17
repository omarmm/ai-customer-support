import math

import pytest

from app.rag.evaluation.retrieval import (
    EvalCase, RelevantRef, evaluate, load_dataset, ndcg_at_k, recall_at_k,
    reciprocal_rank, render_markdown,
)
from app.rag.retrieval.contracts import RetrievalCandidate, RetrievalResult
from app.rag.retrieval.exceptions import RetrievalDeadlineExceeded

GEN = "a" * 64


def cand(path, score=0.5, doc="d"):
    return RetrievalCandidate(
        chunk_id=f"{path}-{score}", document_id=doc, source_path=path, title="t",
        format="markdown", content="x", start_offset=0, end_offset=1, chunk_index=0,
        chunking_config_id="e", embedding_config_id="c", generation_id=GEN, score=score)


def case(*paths):
    return EvalCase("c", "q", tuple(RelevantRef(source_path=p) for p in paths))


def test_recall_counts_distinct_references_within_k():
    results = [cand("a"), cand("x"), cand("b")]

    assert recall_at_k(case("a", "b"), results, 1) == 0.5
    assert recall_at_k(case("a", "b"), results, 3) == 1.0
    assert recall_at_k(case("zzz"), results, 3) == 0.0


def test_recall_undefined_without_relevant_refs():
    with pytest.raises(ValueError):
        recall_at_k(EvalCase("c", "q"), [], 3)


def test_reciprocal_rank_first_hit_and_miss():
    assert reciprocal_rank(case("b"), [cand("a"), cand("b")]) == 0.5
    assert reciprocal_rank(case("q"), [cand("a")]) == 0.0
    assert reciprocal_rank(case("q"), []) == 0.0


def test_ndcg_hand_computed():
    # one relevant ref at rank 2 -> dcg = 1/log2(3); ideal = 1/log2(2) = 1
    assert ndcg_at_k(case("b"), [cand("a"), cand("b")], 10) == pytest.approx(1 / math.log2(3))
    assert ndcg_at_k(case("a"), [cand("a")], 10) == 1.0
    assert ndcg_at_k(case("a"), [], 10) == 0.0


def test_document_id_matching():
    c = EvalCase("c", "q", (RelevantRef(document_id="doc-1"),))

    assert reciprocal_rank(c, [cand("p", doc="doc-1")]) == 1.0


def test_reference_requires_an_identifier():
    with pytest.raises(ValueError):
        RelevantRef()


class Retriever:
    def __init__(self, by_query):
        self.by_query = by_query

    async def retrieve(self, request, *, correlation_id=None):
        value = self.by_query[request.query]
        if isinstance(value, Exception):
            raise value
        return RetrievalResult(GEN, tuple(value))


@pytest.mark.asyncio
async def test_evaluate_aggregates_and_separates_unanswerable_and_failures():
    cases = [
        EvalCase("a", "qa", (RelevantRef(source_path="a.md"),)),
        EvalCase("b", "qb", (RelevantRef(source_path="b.md"),)),
        EvalCase("u", "qu"),
        EvalCase("f", "qf", (RelevantRef(source_path="a.md"),)),
        EvalCase("e", "qe", (RelevantRef(source_path="a.md"),)),
    ]
    retriever = Retriever({
        "qa": [cand("a.md", 0.9)],
        "qb": [cand("x.md", 0.8), cand("b.md", 0.4)],
        "qu": [cand("x.md", 0.7)],
        "qf": RetrievalDeadlineExceeded("x"),
        "qe": [],
    })

    report = await evaluate(retriever, cases)

    assert report["cases_scored"] == 3 and report["cases_failed"] == 1
    assert report["failures"] == [{"case_id": "f", "error_code": "RETRIEVAL_DEADLINE_EXCEEDED"}]
    assert report["metrics"]["recall@1"] == pytest.approx(1 / 3)
    assert report["metrics"]["recall@3"] == pytest.approx(2 / 3)
    assert report["metrics"]["mrr"] == pytest.approx((1 + 0.5 + 0) / 3)
    assert report["metrics"]["empty_result_rate"] == pytest.approx(1 / 4)
    assert report["score_distribution"]["unanswerable_top1"]["mean"] == 0.7
    assert report["generation_ids"] == [GEN]
    assert "recall@5" in render_markdown({**report, "meta": {"date": "d", "git_sha": None}})


@pytest.mark.asyncio
async def test_evaluation_is_deterministic():
    cases = [EvalCase("a", "qa", (RelevantRef(source_path="a.md"),))]
    retriever = Retriever({"qa": [cand("a.md")]})

    assert await evaluate(retriever, cases) == await evaluate(retriever, cases)


def test_dataset_loading_and_validation(tmp_path):
    good = tmp_path / "ok.jsonl"
    good.write_text('{"id":"1","query":"q","relevant":[{"source_path":"a.md"}]}\n\n{"id":"2","query":"u"}\n')

    cases = load_dataset(good)

    assert [c.id for c in cases] == ["1", "2"] and cases[1].relevant == ()
    for bad in ('{"id":"1"}', '{"id":"1","query":"q","relevant":[{}]}', "not json",
                '{"id":"1","query":"q"}\n{"id":"1","query":"r"}'):
        path = tmp_path / "bad.jsonl"
        path.write_text(bad)
        with pytest.raises(ValueError):
            load_dataset(path)


def test_shipped_sample_dataset_loads():
    from pathlib import Path

    root = Path(__file__).resolve().parents[3]
    assert len(load_dataset(root / "evaluation" / "retrieval" / "sample.jsonl")) == 2
