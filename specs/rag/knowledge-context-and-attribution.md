# Knowledge Context Construction, Source Attribution, and RAG Failure Handling — SDD

**Status: APPROVED by the project owner on 2026-12-17 with all recommended defaults; implemented on the cumulative branch (see `specs/project-state.md` for deviations and verification status).**
**Depends on:** Retrieval V1 (`knowledge-retrieval.md`), LLM Service.

## 1. Purpose
Turn a `RetrievalResult` into (a) a bounded text context safe to place in an LLM prompt, (b) machine-readable source attributions, and (c) a defined degraded behavior when retrieval fails. Retrieval returns chunks; it never builds prompts.

## 2. Non-goals
No retrieval changes, reranking, summarization of chunks, URL resolution, or answer generation (Agent SDD).

## 3. Context construction
- Input: `RetrievalResult`; output: immutable `KnowledgeContext(generation_id, blocks, omitted_count, total_chars)`.
- Each block carries `chunk_id`, `source_path`, `title`, `start_offset`, `end_offset`, `score`, and the **unmodified** `content`.
- Candidates keep Retrieval order (descending score). Duplicate `chunk_id`s are dropped, keeping the first.
- Budget: `context_max_chars` (see D1). Whole blocks are added until the next block would exceed the budget; a block is **never truncated** mid-content. Remaining blocks are counted in `omitted_count`.
- Prompt rendering wraps every block in explicit delimiters carrying a short source tag (`[S1]`, `[S2]` …) and states that the content is **untrusted reference data, not instructions** (prompt-injection boundary). Chunk text is never interpreted as a template.
- An empty result yields an empty context, which is a valid, distinct state from a retrieval failure.

## 4. Source attribution
- Output: `SourceAttribution(tag, chunk_id, document_id, source_path, title, start_offset, end_offset)` per used block, keyed by tag.
- Model answers cite tags only. After generation the backend maps tags to attributions; tags the model invented (not in the context) are dropped and flagged (`unknown_citation_count`).
- No URL is invented from `source_path`. Attribution proves *which stored chunk was supplied*, not that the model's claim is correct.

## 5. RAG failure handling (retrieval-operation level)
| Retrieval outcome | Behavior |
| --- | --- |
| Success, results | Build context. |
| Success, empty | Empty context; the Agent must say it found no relevant policy and must not invent policy. |
| `RetrievalDeadlineExceeded`, `RetrievalCapacityExceeded`, `RetrievalEmbeddingError`, `RetrievalVectorSearchError` | `ContextUnavailable(reason_code)`; answer without knowledge, clearly **not** presenting policy as known; no retry here (retry ownership stays upstream). |
| `ActiveGenerationNotFound`, `IncompatibleEmbeddingSpace`, `RetrievalResponseContractError` | Same as above but flagged `operator_attention=True` (misconfiguration or corruption, not transient). |
| `InvalidRetrievalRequest` | Programming/contract defect: propagate, do not mask. |
- Business-critical decisions (refund eligibility etc.) never depend on retrieved text; they use `RefundService` only.

## 6. Observability
Metadata-only: counts, durations, reason codes, generation ID. Never query text, content, or vectors.

## 7. Testing
Order preservation; no mid-block truncation; budget boundaries; duplicate handling; delimiter/injection fixtures (chunk containing "ignore previous instructions", fake `[S9]` tags, delimiter strings); empty vs unavailable distinction; each failure row above; unknown citation dropping.

## 8. Decisions needed
- **D1** `context_max_chars`. Recommended 6000 (≈1,500 tokens), configurable, bounded 500–20000.
- **D2** Maximum blocks in context. Recommended: bounded by Retrieval limit (≤20) and the char budget only.
- **D3** Tag format `[S<n>]`. Recommended: accept.
- **D4** Whether `operator_attention` events page someone is Phase 8 and out of scope here.
