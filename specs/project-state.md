# AI Customer Support Backend — Project State


## Current Position
- Current Phase: Phase 4 — RAG. Ingestion (T255–T259), chunking (T260–T266),
  embeddings (T267–T271), vector storage contracts (T272), the Qdrant client
  adapter (T273), Qdrant container infrastructure/configuration (T274),
  generation collection creation/point upsert (T275), generation
  verification/activation (T276), generation information/explicit deletion
  (T277), and vector storage composition/integration verification (T278) are
  complete and closed.
- T272 — Vector storage contracts and application error taxonomy — complete
  (2aed1a8eaa6a98f207feacce7599f7a7e781f461).
- T273 — Qdrant client adapter and exception normalization — complete
  (fdff9c5afa71dfd96befad72359bc0e35930a036).
- T274 — Qdrant container infrastructure and application configuration —
  complete and verified at `615caa8a2833f8dd34fe86cc51c989117cf0c9db`
  (`fix(rag): isolate qdrant url configuration test`) on
  `feature/t274-qdrant-infrastructure-handoff`, after the prepared
  implementation at `51d9d50d724566a6da52d36e8b17c067d0ade310`.
- T275 — Generation collection creation and point upsert — complete and
  verified at `216545889b0804306e27f6b0883c34bb5e58bcc3`
  (`test(rag): cover ambiguous upsert completion states`) on
  `feature/t274-qdrant-infrastructure-handoff`, against base
  `f389895506ada89e32f0c36651ceb1c518f3d845`.
- T276 — Generation verification and activation lifecycle — complete and
  verified at `b898f65` (`test(rag): fix alias operation test double`) on
  `feature/t276-generation-verification-activation`, after the prepared
  implementation at `b86e895`
  (`feat(rag): verify and activate vector generations`) and base
  `92444a9c3a05fec79b9603df53666afd102f042f`.
- T277 — Generation information and explicit deletion — complete and verified
  at `7c7f855` (`fix(rag): preserve generation management error causes`) on
  `feature/t277-generation-info-deletion`, after the prepared implementation at
  `0c0d7716b7b68a46687b7334b91e81519a23a2c0`
  (`style(test): wrap invalid metadata assertion`) and base
  `1a5f431860b11c5419a9a1bb9ced88ac57cecc9e` (master).
- T278 — Vector storage composition and integration verification — complete and
  verified at `e63952fad1ba2c12477e02cfa384512242b6320e`
  (`test(rag): narrow startup network guard`) on
  `feature/t278-vector-storage-composition`, after the prepared implementation
  at `4bd41543dde2cc4c52299cfaa0d2b702082cae6b` and base
  `b08225e864ad386f0a558620e9343d318caec903` (master).
- The Vector Storage specification (specs/rag/knowledge-vector-storage.md)
  and task breakdown (specs/rag/knowledge-vector-storage-tasks.md) were
  approved on 2026-11-03. T272–T278 were closed after verification.
- T279 — Embeddings query-operation amendment EMB-Q-001 — approved and merged
  on 2026-11-14 (merge commit
  09e8989dad844ef9f0b2e28812e2add03f8ec690).
- T280 — Query embedding operation — complete and verified at the
  documentation-only finalization commit on
  `feature/t280-embeddings-query-operation`, after the prepared snapshot
  `07fe5b8459e72164b02215f126fafef08c909a64` and base
  `09e8989dad844ef9f0b2e28812e2add03f8ec690`. No next task was started; T281
  is not authorized. PR #11 remains Draft, open, and unmerged.
- Embedding/tokenizer decision approved (2026-10-23) at
  specs/rag/embedding-tokenizer-decision.md; pinned tokenizer identity:
  tokenizers:0.23.3:nomic-ai/nomic-embed-text-v1.5@e9b6763023c676ca8431644204f50c2b100d9aab:d241a60d5e8f04cc1b2b3e9ef7a4921b27bf526d9f6050ab90f9267a1f9e5c66
- Live embedding conformance evidence (2026-10-25): served model
  nomic-embed-text:v1.5, observed dimension 768, all returned values finite;
  the served model digest is evidence only, not runtime verification.

## Last Completed Task — T280
- Task: T280 — Query embedding operation implementation and offline tests.
- Approved specification: `specs/rag/knowledge-document-embeddings.md`,
  Amendment EMB-Q-001. Approved task breakdown:
  `specs/rag/knowledge-document-embeddings-query-tasks.md`, §3.
- Prepared implementation snapshot:
  `07fe5b8459e72164b02215f126fafef08c909a64`
  (`test(rag): cover QueryEmbedding public export`) on
  `feature/t280-embeddings-query-operation`, against base
  `09e8989dad844ef9f0b2e28812e2add03f8ec690` (T279 merge commit). The head
  verified before closure was `b34a8f3`
  (`docs(rag): authorize T280 verification finalization`); the prepared
  snapshot was confirmed as its ancestor.
- Scope delivered: `src/app/rag/embeddings/contracts.py` adds the frozen
  `QueryEmbedding` contract (exact `EmbeddingConfig` identity, immutable float
  tuple of the configured dimension, non-negative non-boolean `retry_count`,
  and `embedding_config_id` derived from `config.config_id`) and exports it in
  `__all__`. `src/app/rag/embeddings/service.py` adds
  `EmbeddingService.embed_query()`, which rejects non-string, empty, and
  whitespace-only input before any provider call; preserves the original
  non-empty query exactly; applies `config.query_prefix` exactly once; calls
  the existing provider with one text and the configured per-attempt timeout;
  validates one returned vector (count, dimension, numeric/non-boolean,
  finite); returns a `QueryEmbedding` only on success; and reuses the existing
  `EmbeddingRetryPolicy` and provider-error normalization with unchanged
  `max_retries=2` semantics. `tests/rag/embeddings/test_contracts.py` adds the
  public-export regression plus immutability, shared-identity, and invalid-value
  tests; `tests/rag/embeddings/test_service.py` adds input, prefix, response,
  retry, permanent-error, timeout, cancellation, privacy, and unexpected-error
  tests; `tests/rag/embeddings/test_ollama_conformance.py` adds the opt-in
  `RUN_LIVE_OLLAMA=1` query conformance case. No provider, composition,
  settings, endpoint, startup, Qdrant, database, HTTP, Retrieval, or
  `app.llm.*` changes were added.
- Verification (2026-11-14; image `ai-customer-support-t280-verify:local`, ID
  `sha256:a8275cab5d3d82c3dfeb930c06968ea8b5065b98ef567266a4b10b3925497bf0`;
  Qdrant image `ai-customer-support-qdrant:v1.20.0`, ID
  `sha256:42574bd137d89e4097ddb69965b6502ff045e7b539a4089fa0b498a04eb93be2`;
  no repository bind mount in image verification runs):
  - Scope review: `git status --short` was clean; the branch was
    `feature/t280-embeddings-query-operation`;
    `git merge-base --is-ancestor 07fe5b8 HEAD` returned exit 0. The diff
    against the approved base changed only the five authorized
    implementation/test files plus `specs/project-state.md`,
    `specs/rag/knowledge-document-embeddings-query-tasks.md`, and
    `specs/roadmap.md`. Commits after the prepared snapshot were
    documentation-only. No secrets, configuration, or unrelated changes were
    present.
  - Build: `docker build -t ai-customer-support-t280-verify:local .` →
    exit 0.
  - Focused offline Embeddings suite: `docker run --rm --network none
    ai-customer-support-t280-verify:local python -m pytest -q
    tests/rag/embeddings/test_contracts.py tests/rag/embeddings/test_service.py`
    → 215 passed, exit 0.
  - Docker Compose validation and runtime: `docker compose config` → exit 0;
    `docker compose up -d postgres qdrant` → exit 0 with both containers
    reporting `healthy`. Qdrant `/readyz` returned HTTP 200
    (`all shards are ready`). `docker compose up -d api` → exit 0; `GET
    /health` returned HTTP 200 `{"status": "ok"}`. `docker compose down` →
    exit 0 and removed all three containers and the project network.
  - Full regression: `docker run --rm --network ai-customer-support_default
    --add-host host.docker.internal:host-gateway --env-file .env
    ai-customer-support-t280-verify:local python -m pytest tests -q` →
    1048 passed, 9 skipped, exit 0. The skips were the 4 opt-in live Ollama
    conformance tests (`RUN_LIVE_OLLAMA=1`), the 4 environment-conditional
    ingestion permission fixtures (`root bypasses permission checks`), and the
    opt-in Qdrant container integration test.
  - Whitespace/error check:
    `git diff --check 09e8989dad844ef9f0b2e28812e2add03f8ec690...HEAD` →
    clean, exit 0.
  - Startup/network boundary: an in-image `TestClient` run with `--network
    none`, `--env-file .env`, and `socket.socket.connect`,
    `socket.socket.connect_ex`, and `socket.create_connection` replaced by
    failing stubs → application startup completed, `/health` returned HTTP 200
    `{"status": "ok"}`, `app.state.embedding_service` was an
    `EmbeddingService` exposing `embed_query`, and `QueryEmbedding` was
    importable from the public contracts module. No network access occurred.
  - Negative requirements: non-string, empty, and whitespace-only queries are
    rejected before any provider call; the original query is preserved and the
    prefix is applied exactly once; zero, multiple, wrong-dimension, malformed,
    boolean, non-finite, and unexpected provider outputs fail with the stable
    Embeddings errors; permanent errors are not retried; retryable errors
    observe the existing policy and report the retry count; the configured
    timeout is used on every attempt; cancellation propagates unchanged; error
    messages do not contain the query; and no second provider, configuration,
    retry policy, Qdrant, database, HTTP, Retrieval, or `app.llm.*` dependency
    was added.
  - Live Ollama conformance was not run: `RUN_LIVE_OLLAMA=1` was not enabled
    and no live-model verification is claimed. The default suites remained
    offline except for the PostgreSQL-backed domain regression.
  - Boundary scan: changed production modules import only the standard library
    and existing `app.rag.embeddings`/`app.rag.chunking` modules; no Qdrant,
    SQLAlchemy, psycopg, FastAPI, HTTPX, Retrieval, or `app.llm.*` import was
    introduced.
- Outcome: T280 acceptance criteria in Amendment EMB-Q-001 §A.2–§A.11 and the
  approved §3 task breakdown are met. The query operation, immutable result
  contract, shared config identity, validation, retry/timeout/cancellation
  behavior, privacy constraints, and offline tests are present, and the full
  regression suite passes. T280 is closed. No next task was started, T281
  remains unauthorized, and PR #11 remains Draft, open, and unmerged. The
  finalization commit is this documentation-only closure commit; its SHA is
  recorded in Git history.
- Remaining work: T281 (Vector Storage generation-identity amendment) is not
  authorized. Retrieval implementation remains blocked until the separately
  approved Vector Storage amendment and its implementation and verification are
  complete. PR #11 must not be merged without an explicit owner request.

## Previously Completed Task — T278
- Task: T278 — Vector storage composition and integration verification
- Prepared implementation commit:
  `4bd41543dde2cc4c52299cfaa0d2b702082cae6b`
  (`style(test): simplify startup network guard`) on
  `feature/t278-vector-storage-composition`, against base
  `b08225e864ad386f0a558620e9343d318caec903` (master). Verification found and
  fixed one in-scope startup-test defect at
  `e63952fad1ba2c12477e02cfa384512242b6320e`
  (`test(rag): narrow startup network guard`). Finalization is this
  documentation-only closure commit; its SHA is recorded in Git history.
- Scope delivered: new `src/app/rag/vector_storage/composition.py` with
  `build_vector_store(settings)`, which constructs one `QdrantClientConfig` from
  explicit `qdrant_url`/`qdrant_api_key` settings and delegates to the approved
  `QdrantClientAdapter.from_config`. `src/app/main.py` startup lifespan exposes
  that single application-owned instance through `app.state.vector_store`
  alongside the existing chunking and embedding services. New
  `tests/rag/vector_storage/test_composition.py` covers explicit setting
  forwarding, network-free factory construction, one-instance startup, the
  health endpoint, and the absence of Qdrant I/O during startup; new
  `tests/rag/vector_storage/test_qdrant_integration.py` is an opt-in
  container-backed lifecycle test. No endpoint, retrieval semantics, search
  implementation, configuration, Docker, or other subsystem changes were added.
- Verification (2026-11-09; final API image `ai-customer-support-api:latest`,
  ID `sha256:14e46b2fc061420aa741979acfd1f871f6b2cbad4f14f3e26d86523b58d044cd`;
  Qdrant image `ai-customer-support-qdrant:v1.20.0`, ID
  `sha256:42574bd137d89e4097ddb69965b6502ff045e7b539a4089fa0b498a04eb93be2`;
  no repository bind mount in image-level verification runs):
  - Scope review: `git diff b08225e8 4bd4154` was limited to
    `src/app/main.py`, `src/app/rag/vector_storage/composition.py`,
    `tests/rag/vector_storage/test_composition.py`,
    `tests/rag/vector_storage/test_qdrant_integration.py`, the two authorized
    specification files, and `specs/project-state.md`. The verification fix
    touched only `tests/rag/vector_storage/test_composition.py`. No unrelated
    files, secrets, endpoints, retrieval behavior, or configuration changes.
  - `docker compose config` → exit 0; the project network, pinned Qdrant image,
    healthcheck, and `service_healthy` dependency remain intact.
  - Build: `docker compose build api qdrant` → exit 0. The API image was rebuilt
    after the test fix; the Qdrant image reused its cached pinned layers.
  - Defect found and fixed: the first focused run failed
    `test_application_startup_exposes_one_vector_store_without_qdrant_io`
    (1 failed, 192 passed, 1 skipped) with
    `AssertionError: network access attempted during application startup`. The
    test replaced the `socket.socket` class, which also intercepted anyio's
    internal AF_UNIX `socketpair()` used to run `TestClient`; this was not
    Qdrant I/O. The guard now patches `socket.socket.connect`,
    `socket.socket.connect_ex`, and `socket.create_connection`, which still
    fail on any outbound connection. No production code changed.
  - Focused compose suite: `docker compose exec -T api pytest
    tests/rag/vector_storage -q` → 193 passed, 1 skipped, exit 0. The skip is
    the opt-in Qdrant integration test.
  - Focused in-image suite without a bind mount: `docker run --rm --network none
    ai-customer-support-api:latest python -m pytest tests/rag/vector_storage -q`
    → 193 passed, 1 skipped, exit 0.
  - Docker Compose runtime: `docker compose up -d` → exit 0; PostgreSQL and
    Qdrant reported `healthy` and the API started. Qdrant `/readyz` returned
    HTTP 200 (`all shards are ready`) and API `/health` returned HTTP 200
    `{"status": "ok"}`. `docker compose down` → exit 0; all three containers and
    the project network were removed.
  - Live Qdrant lifecycle integration (real Qdrant v1.20.0): `docker compose
    exec -T -e RUN_QDRANT_INTEGRATION=1 api pytest
    tests/rag/vector_storage/test_qdrant_integration.py -q` → 1 passed, exit 0.
    The same test in-image on the Compose network → 1 passed, exit 0. It created
    two uniquely named generations, upserted a point into each, verified each,
    activated A then B, inspected both (A inactive with 1 point, B active with
    1 point), and deleted inactive A. Teardown removed the temporary alias and
    the remaining collection; `/collections` and `/aliases` were both empty
    afterward.
  - Full regression via Compose: `docker compose exec -T api pytest tests -q`
    → 1008 passed, 8 skipped, exit 0. Full regression in-image without a bind
    mount on the Compose network → 1008 passed, 8 skipped, exit 0. The skips are
    the 4 unchanged environment-conditional ingestion permission fixtures, the
    3 opt-in live embedding conformance tests, and the opt-in Qdrant
    integration test.
  - Startup/network boundary: an in-image `TestClient` run with
    `--network none`, `--env-file .env`, and `socket.socket.connect`,
    `socket.socket.connect_ex`, and `socket.create_connection` replaced by
    failing stubs → application startup completed; `app.state.vector_store` was
    a `QdrantClientAdapter` whose underlying client was a `QdrantClient`; and
    `/health` returned HTTP 200 `{"status": "ok"}`. No Qdrant request occurred.
  - Negative requirements: startup exposes exactly one vector-store instance;
    construction receives explicit settings and the approved adapter; the
    factory and application startup perform no Qdrant network I/O; `/health`
    remains a static endpoint independent of Qdrant; and no endpoint, search
    implementation, retrieval semantics, or additional subsystem wiring was
    introduced.
  - Boundary scan: composition imports only application settings and the
    application-owned adapter; Qdrant SDK types remain confined to the adapter
    and tests. `git diff --check` → clean, exit 0.
- Outcome: T278 acceptance criteria in the task breakdown and §7.4 are met. The
  storage subsystem is composed once from explicit settings and exposed through
  `app.state.vector_store`, startup remains network-free, the container-backed
  lifecycle passes, and the full regression suite passes. T278 is closed. No
  next task was started. PR #8 was merged into master at
  `41025def5bcd31b7d84165f88cb07d26e73be5c4`.

## Previously Completed Task — T277
- Task: T277 — Generation information and explicit deletion
- Prepared implementation commit:
  `0c0d7716b7b68a46687b7334b91e81519a23a2c0`
  (`style(test): wrap invalid metadata assertion`) on
  `feature/t277-generation-info-deletion`, against base
  `1a5f431860b11c5419a9a1bb9ced88ac57cecc9e` (master). Verification found and
  fixed one in-scope cause-chain defect at
  `7c7f85550b7a5ec7dbb446c72a4d1c5e8217d7dc`
  (`fix(rag): preserve generation management error causes`). Finalization is this
  documentation-only closure commit; its SHA is recorded in Git history.
- Scope delivered: `src/app/rag/vector_storage/qdrant_adapter.py` now implements
  `get_generation_info`, which loads the derived generation collection through
  the normalized retry boundary, requires one unnamed dense vector
  configuration, reads the actual vector dimension and distance, requires an
  exact `count(exact=True)` non-negative point count, reads the current
  `knowledge_vectors_active` alias target, and constructs the immutable
  `GenerationInfo` only from actual Qdrant metadata. Missing collections
  normalize to `VECTOR_GENERATION_NOT_FOUND`. The adapter also implements
  `delete_generation`, which derives the collection name, resolves existence
  independently, rejects deletion when the collection is the current active
  alias target, re-reads alias state immediately before deletion, requires an
  explicit `True` deletion confirmation, never mutates the active alias, performs
  no automatic cleanup, and constructs the immutable `GenerationDeletionResult`
  only after confirmed deletion. Missing collections raise
  `VECTOR_GENERATION_NOT_FOUND`; active-generation deletion raises
  `VECTOR_GENERATION_ACTIVE_DELETE_REJECTED`; operational failures use the
  normalized storage taxonomy. New
  `tests/rag/vector_storage/test_generation_management.py` covers active and
  inactive info, exact counts, missing collections, invalid metadata, missing
  and active deletion rejection, inactive deletion, unconfirmed deletion,
  operational and existence-check failures, and the pre-deletion alias recheck;
  `tests/rag/vector_storage/test_qdrant_adapter.py` now guards the authorized
  T277 methods. No composition wiring, retrieval behavior, endpoint,
  configuration, Docker, or application startup changes were added.
- Verification (2026-11-09; image `ai-customer-support-t277:local`, ID
  `sha256:87947c9c54fd7f30a6abdfa8d41e4e5518c9b1165a075cafa711e8f12a8ea1ce`;
  Qdrant image `ai-customer-support-qdrant:v1.20.0`, ID
  `sha256:a13177399a78a20dd70fa38c8b2614a4c202dcf95b29ac67065f4fe02479262e`;
  no repository bind mount in image verification runs):
  - Scope review: `git diff 1a5f4318 0c0d771` was limited to
    `src/app/rag/vector_storage/qdrant_adapter.py`,
    `tests/rag/vector_storage/test_generation_management.py`,
    `tests/rag/vector_storage/test_qdrant_adapter.py`, the two authorized
    specification files, and `specs/project-state.md`. The verification fix
    touched only the adapter and the new management test file. No unrelated
    files, secrets, configuration, startup, or composition changes.
  - Pinned API confirmation inside the image: `qdrant-client` 1.20.0.
    `QdrantClient.delete_collection(...) -> bool`;
    `QdrantClient.get_collection(...) -> CollectionInfo`;
    `QdrantClient.count(..., exact=True) -> CountResult`;
    `QdrantClient.get_aliases(...) -> CollectionsAliasesResponse`; and
    `models.Distance.COSINE` reports the application string `Cosine`. This
    matches the adapter's confirmation, metadata, count, and alias logic.
  - Build: `docker build -t ai-customer-support-t277:local .` → exit 0.
  - Defect found and fixed: the new T277 error paths re-raised an
    already-normalized `VectorStoreError` with `from exc`, which made
    `__cause__` self-referential and destroyed the original cause chain. The
    adapter now re-raises already-normalized storage errors unchanged and
    normalizes only raw SDK/transport exceptions; focused cause-chain assertions
    and an existence-check failure test were added. No approved contract or
    scope changed.
  - Focused offline suite: `docker run --rm --network none
    ai-customer-support-t277:local python -m pytest tests/rag/vector_storage -q`
    → 190 passed, exit 0.
  - Docker Compose runtime: `docker compose config` → exit 0;
    `docker compose up -d postgres qdrant` → exit 0; PostgreSQL and Qdrant both
    reported `healthy`. Qdrant `/readyz` returned HTTP 200
    (`all shards are ready`) and `/healthz` returned HTTP 200
    (`healthz check passed`); the container healthcheck reported `healthy`.
  - Live Qdrant lifecycle integration (in-image, Compose network, real
    Qdrant v1.20.0): create generation A → 3-point upsert → verify (3/3, 768,
    Cosine); info before activation returned `is_active=False`, `point_count=3`,
    `vector_size=768`, `distance="Cosine"`; first activation returned
    `previous_generation_id=None`; info after activation returned
    `is_active=True`; create generation B → 1-point upsert → verify; info for B
    returned `is_active=False`; inactive deletion of B returned a confirmed
    immutable result; subsequent info for B raised
    `VECTOR_GENERATION_NOT_FOUND`; generation A remained active with 3 points;
    deleting active generation A raised
    `VECTOR_GENERATION_ACTIVE_DELETE_REJECTED` and left the alias unchanged; and
    deleting a missing generation raised `VECTOR_GENERATION_NOT_FOUND`. All
    checks passed, exit 0. Test generation IDs:
    `45e01a8c80685f0910a0656a9a8673a0287a4f6c1a1b0de29b66e0880f0e378f` (A)
    and `4b5ed3c1b22ca3f31bf8aae3d4fbcdea8ef5f4462b3f874af9f634563d8bb002`
    (B); both were removed during script cleanup.
  - Full regression: `docker run --rm --network ai-customer-support_default
    --add-host host.docker.internal:host-gateway --env-file .env
    ai-customer-support-t277:local python -m pytest tests -q` → 1005 passed,
    7 skipped, exit 0. The skips are the 4 unchanged environment-conditional
    ingestion permission fixtures plus the 3 opt-in live embedding conformance
    tests.
  - Startup/network boundary: an in-image `TestClient` run with `--network
    none`, `--env-file .env`, and `socket.socket.connect`,
    `socket.create_connection`, and `QdrantClient.__init__` replaced by failing
    stubs → application startup completed; `/health` returned HTTP 200
    `{"status": "ok"}`; `chunking_service` and `embedding_service` were present
    and no `vector_store` was constructed. No Qdrant network I/O occurred.
  - Negative requirements: the lifecycle guard asserts `get_generation_info` and
    `delete_generation` exist while `search` remains absent; missing generation
    info/deletion raises `VECTOR_GENERATION_NOT_FOUND`; active-generation
    deletion raises `VECTOR_GENERATION_ACTIVE_DELETE_REJECTED` before any delete
    call; inactive deletion returns a result only after explicit `True`
    confirmation; alias state is re-read immediately before deletion; deletion
    never mutates the active alias; no automatic cleanup is introduced; and
    normalized failure causes remain chained without exposing SDK types.
  - Boundary scan: only `src/app/rag/vector_storage/qdrant_adapter.py` imports
    `qdrant_client` under `src/`; public adapter signatures return
    application-owned DTOs. `git diff --check` → clean, exit 0.
- Outcome: T277 acceptance criteria in the task breakdown and §5, §6.2, §7.1
  (get/delete), §9, and §11 are met. T277 is closed. T278 was subsequently
  implemented, verified, and closed as recorded above; no next task was started
  and no merge was performed.

## Previously Completed Task — T276
- Task: T276 — Generation verification and activation lifecycle
- Prepared implementation commit:
  `b86e89542f73a6f6d9dd99c0ca98dfa308940296`
  (`feat(rag): verify and activate vector generations`) on
  `feature/t276-generation-verification-activation`, against base
  `92444a9c3a05fec79b9603df53666afd102f042f` (master). Verification found and
  fixed one in-scope test-double defect at
  `b898f65a0e2e5ac538ddcf0bd9ee54c45f573004`
  (`test(rag): fix alias operation test double`). Finalization is this
  documentation-only closure commit; its SHA is recorded in Git history.
- Scope delivered: `src/app/rag/vector_storage/qdrant_adapter.py` now implements
  `verify_generation`, which loads the derived generation collection through the
  normalized retry boundary, requires one unnamed 768-dimensional
  `models.VectorParams` configuration with Cosine distance, requires an exact
  `count(exact=True)` point count equal to the requested expected count, and
  constructs `GenerationVerificationResult` only after every check passes. All
  verification failures normalize to `VECTOR_GENERATION_BUILD_FAILED` while
  preserving the normalized underlying cause chain. Successful verification is
  tracked per adapter instance and invalidated by `create_generation` and
  `upsert_points`. The adapter also implements `activate_generation`, which
  requires a successful prior verification in the same adapter, re-verifies
  immediately before the alias switch, validates the current
  `knowledge_vectors_active` target against the generation namespace and the
  64-character lowercase hexadecimal generation ID, and performs exactly one
  atomic `update_collection_aliases` call: a single create operation for a first
  activation, or delete-plus-create operations for a replacement. It requires
  an explicit `True` confirmation, reconciles a lost response by re-reading
  alias state, never deletes the previous generation, preserves the previous
  alias target on failure, and normalizes every activation failure to
  `VECTOR_GENERATION_ACTIVATION_FAILED`. New
  `tests/rag/vector_storage/test_generation_lifecycle.py` covers verification
  schema/count checks, first and replacement activation, unverified and
  failed-build rejection, re-verification, lost-response reconciliation,
  unconfirmed alias operations, and verification invalidation after a later
  upsert; `tests/rag/vector_storage/test_qdrant_adapter.py` now guards the
  authorized T276 lifecycle methods. No T277/T278 inspection or deletion
  operations, composition wiring, retrieval behavior, endpoint, configuration,
  or application startup changes were added.
- Verification (2026-11-08; image `ai-customer-support-t276:local`, ID
  `sha256:7bcc67a45e43b4ae7815d44d435bc43dbc8d40a415b569c30a3b112688488024`;
  Qdrant image `ai-customer-support-qdrant:v1.20.0`, ID
  `sha256:a13177399a78a20dd70fa38c8b2614a4c202dcf95b29ac67065f4fe02479262e`;
  no repository bind mount in image verification runs):
  - Scope review: `git diff 92444a9 b86e895` was limited to
    `src/app/rag/vector_storage/qdrant_adapter.py`,
    `tests/rag/vector_storage/test_generation_lifecycle.py`,
    `tests/rag/vector_storage/test_qdrant_adapter.py`, the two authorized
    specification files, and `specs/project-state.md`. The verification fix
    touched only the new lifecycle test file. No unrelated files, secrets,
    configuration, startup, or composition changes.
  - Pinned API confirmation inside the image: `qdrant-client` 1.20.0.
    `QdrantClient.update_collection_aliases(...) -> bool`;
    `QdrantClient.get_aliases(...) -> CollectionsAliasesResponse`;
    `QdrantClient.count(..., exact=True) -> CountResult`; and
    `CreateAliasOperation`/`DeleteAliasOperation` each expose only their own
    alias field. This matches the adapter's confirmation, reconciliation, count,
    and operation construction logic.
  - Build: `docker build -t ai-customer-support-t276:local .` → exit 0.
  - Defect found and fixed: the first focused run failed
    `test_first_activation_creates_the_fixed_alias_atomically` and
    `test_replacement_activation_atomically_retains_previous_generation`
    (2 failed, 176 passed) because the new test double read the unset
    `delete_alias`/`create_alias` attribute directly, which qdrant-client 1.20.0
    omits on the other operation type. The double now uses `getattr`, matching
    production behavior. No production code was changed for this fix; focused,
    full, and live suites were rerun afterward.
  - Focused offline suite: `docker run --rm --network none
    ai-customer-support-t276:local python -m pytest tests/rag/vector_storage -q`
    → 178 passed, exit 0.
  - Docker Compose runtime: `docker compose config` → exit 0;
    `docker compose up -d postgres qdrant` → exit 0; PostgreSQL and Qdrant both
    reported `healthy`. Qdrant `/readyz` returned HTTP 200
    (`all shards are ready`) and `/healthz` returned HTTP 200
    (`healthz check passed`); the container healthcheck exited 0.
  - Live Qdrant lifecycle integration (in-image, Compose network, real
    Qdrant v1.20.0): create → 3-point upsert → verify (3/3, 768, Cosine);
    wrong-count verification rejected with `VECTOR_GENERATION_BUILD_FAILED`;
    first activation returned `previous_generation_id=None` and moved
    `knowledge_vectors_active` to the target; replacement activation returned
    the previous generation ID, moved the alias atomically, and left the
    previous collection present; already-active activation was idempotent with
    `previous_generation_id` equal to the active generation; unverified
    activation was rejected with `VECTOR_GENERATION_ACTIVATION_FAILED` and the
    alias unchanged; an upsert after verification invalidated the precondition
    and activation failed with the alias unchanged; zero-point verification
    succeeded; and verification of a missing collection failed with
    `VECTOR_GENERATION_BUILD_FAILED`. All checks passed, exit 0.
  - Full regression: `docker run --rm --network ai-customer-support_default
    --add-host host.docker.internal:host-gateway --env-file .env
    ai-customer-support-t276:local python -m pytest tests -q` → 993 passed,
    7 skipped, exit 0. The skips are the 4 unchanged environment-conditional
    ingestion permission fixtures plus the 3 opt-in live embedding conformance
    tests.
  - Startup/network boundary: an in-image `TestClient` run with `--network
    none`, `--env-file .env`, and `socket.socket.connect`,
    `socket.create_connection`, and `QdrantClient.__init__` replaced by failing
    stubs → application startup completed; `/health` returned HTTP 200
    `{"status": "ok"}`; `chunking_service` and `embedding_service` were present
    and no `vector_store` was constructed. No Qdrant network I/O occurred.
  - Negative requirements: the lifecycle guard asserts `create_generation`,
    `upsert_points`, `verify_generation`, and `activate_generation` exist while
    `get_generation_info` and `delete_generation` remain absent; activation
    before verification is rejected without any alias operation; wrong point
    counts and missing collections are rejected without false success; failed
    alias updates leave the previous target unchanged; verification is
    invalidated by later writes; and activation/verification failures preserve
    the normalized underlying cause chain without exposing SDK types.
  - Boundary scan: only `src/app/rag/vector_storage/qdrant_adapter.py` imports
    `qdrant_client` under `src/`; public adapter signatures return
    application-owned DTOs. `git diff --check` → clean, exit 0.
- Outcome: T276 acceptance criteria in §5.2–§5.4, §6.1, §7.1 (verify/activate),
  §9, §11, and the T276 task breakdown are met. T276 is closed. T277 and T278
  were subsequently implemented, verified, and closed as recorded above; no next
  task was started and no merge was performed.

## Previously Completed Task — T275
- Task: T275 — Generation collection creation and point upsert
- Verified implementation commit: `216545889b0804306e27f6b0883c34bb5e58bcc3`
  (`test(rag): cover ambiguous upsert completion states`) on
  `feature/t274-qdrant-infrastructure-handoff`, against base
  `f389895506ada89e32f0c36651ceb1c518f3d845`. Finalization is this
  documentation-only closure commit (`docs: record T275 verification and
  closure in project state`); its SHA is recorded in Git history.
- Scope delivered: `src/app/rag/vector_storage/qdrant_adapter.py` now implements
  `create_generation` with the fixed 768-dimensional Cosine vector schema and
  the seven exact payload indexes, and `upsert_points` with ordered point
  conversion, deterministic UUIDv5 IDs, adapter-added `generation_id`, and
  required `COMPLETED` operation status. Failures normalize to
  `VECTOR_GENERATION_BUILD_FAILED` while preserving the normalized underlying
  cause and cause chain. New `tests/rag/vector_storage/test_generation_build.py`
  covers the build operations; `tests/rag/vector_storage/test_qdrant_adapter.py`
  now guards that only T275's create/upsert methods exist. The specification and
  task breakdown record the T275 authorization. No T276/T277 lifecycle
  operations, composition wiring, retrieval behavior, endpoint, or application
  startup changes were added.
- Verification (2026-11-07; image `ai-customer-support-t275:local`, ID
  `sha256:a2eb29879c654efc03ee61f5681c5f16ce9a07e692ced0e7e2463372852e5a9d`;
  no repository bind mount in image verification runs):
  - Scope review: `git diff f3898955 2165458` was limited to
    `src/app/rag/vector_storage/qdrant_adapter.py`,
    `tests/rag/vector_storage/test_generation_build.py`,
    `tests/rag/vector_storage/test_qdrant_adapter.py`, the two authorized
    specification files, and `specs/project-state.md`. No unrelated files,
    secrets, configuration, or startup changes.
  - Pinned API confirmation inside the image: `qdrant-client` 1.20.0.
    `QdrantClient.create_collection` returns `bool` from REST
    `InlineResponse2001.result`; `create_payload_index(..., wait=True)` and
    `upsert(..., wait=True)` return `UpdateResult`; `UpdateStatus` contains
    `ACKNOWLEDGED`, `COMPLETED`, and `WAIT_TIMEOUT`. This matches the adapter's
    `created is True` and `COMPLETED` checks.
  - Build: `docker build -t ai-customer-support-t275:local .` → exit 0.
  - Focused offline suite: `docker run --rm --network none
    ai-customer-support-t275:local python -m pytest tests/rag/vector_storage -q`
    → 164 passed, exit 0.
  - Full regression: `docker run --rm --network ai-customer-support_default
    --add-host host.docker.internal:host-gateway --env-file .env
    ai-customer-support-t275:local python -m pytest tests -q` → 979 passed,
    7 skipped, exit 0. The skips are the 4 unchanged environment-conditional
    ingestion permission fixtures plus the 3 opt-in live embedding conformance
    tests (all require `RUN_LIVE_OLLAMA=1`). PostgreSQL was started with
    `docker compose up -d postgres` and reported `healthy`.
  - Startup/network boundary: an in-image `TestClient` run with `--network
    none`, `--env-file .env`, and `socket.socket.connect`,
    `socket.create_connection`, and `QdrantClient.__init__` replaced by failing
    stubs → application startup completed; `/health` returned HTTP 200
    `{"status": "ok"}`; `chunking_service` and `embedding_service` were present
    and no `vector_store` was constructed. No Qdrant network I/O occurred.
  - Negative requirements: the lifecycle guard asserts `create_generation` and
    `upsert_points` exist while `verify_generation`, `activate_generation`,
    `get_generation_info`, and `delete_generation` remain absent; invalid
    adapter request types are rejected before SDK I/O; a caller-supplied
    `generation_id` payload key is rejected by the approved contracts;
    unconfirmed creation/index operations and ambiguous upsert statuses
    (`None`, `ACKNOWLEDGED`) raise `VECTOR_GENERATION_BUILD_FAILED` without
    false success.
  - Boundary scan: only `src/app/rag/vector_storage/qdrant_adapter.py` imports
    `qdrant_client`/`httpx` under `src/`; public adapter signatures return
    application-owned DTOs. `git diff --check` → clean, exit 0.
  - No defect was found during verification; no implementation code changed.
- Outcome: T275 acceptance criteria in §5.2–§5.4, §7.1 (create/upsert), §8,
  §9, and the T275 task breakdown are met. T275 is closed. T276, T277, and T278
  were subsequently implemented, verified, and closed as recorded above.

## Previously Completed Task — T274
- Commit: `615caa8a2833f8dd34fe86cc51c989117cf0c9db`
  (`fix(rag): isolate qdrant url configuration test`), on
  `feature/t274-qdrant-infrastructure-handoff`. The prepared implementation is
  `51d9d50d724566a6da52d36e8b17c067d0ade310`; verification started from
  prepared ref `963c6c89fb11bf58adfa6a8256388a0376bb30ec` and base master
  `ded515068f03edfd3c3ccd8d7ca1a349130bf7db`. This project state record
  follows in a separate documentation commit.
- Scope delivered: `docker/qdrant/Dockerfile` extends the pinned
  `qdrant/qdrant:v1.20.0` base and installs only `curl` for the readiness
  probe. `docker-compose.yml` builds and tags
  `ai-customer-support-qdrant:v1.20.0`, runs
  `curl -fsS http://localhost:6333/readyz` with interval 10s, timeout 5s,
  5 retries, and a 10s start period, and makes the API depend on
  `condition: service_healthy`. `.env.example` documents `QDRANT_URL` and the
  optional `QDRANT_API_KEY`; `src/app/core/config.py` adds
  `qdrant_api_key: str | None = Field(default=None, min_length=1)`; and
  `tests/rag/vector_storage/test_configuration.py` covers the required URL,
  optional API key, rejected empty key, and documented connection settings. No
  Qdrant client construction, composition wiring, generation lifecycle,
  endpoint, persistence, or retrieval behavior was added.
- Verification (2026-11-06; app image `ai-customer-support-t274:local`, ID
  `sha256:124d43a3e40ba205a0ab375587c29e256d439f44b4c1e157de314a5c0026cd5b`;
  Qdrant image `ai-customer-support-qdrant:v1.20.0`, ID
  `sha256:a13177399a78a20dd70fa38c8b2614a4c202dcf95b29ac67065f4fe02479262e`;
  no repository bind mount in image verification runs):
  - Scope review: the base-to-head diff was limited to T274 files —
    `docker/qdrant/Dockerfile`, `docker-compose.yml`, `.env.example`,
    `src/app/core/config.py`,
    `tests/rag/vector_storage/test_configuration.py`, and the T274
    authorization/state documentation. No secret values were added.
  - `docker compose config` → exit 0. Pinned Qdrant image/tag, healthcheck
    command and timing, API `service_healthy` dependency, the
    `ai-customer-support_default` project network, and the
    `postgres_data`/`qdrant_data` named volumes are all present.
  - `docker compose build qdrant` → exit 0; the pinned base resolved to
    `qdrant/qdrant:v1.20.0@sha256:9bfc89f9914fc14876a88c05270685921a55b8877b254a98bcc1cc2f0a424cd2`.
  - `docker compose up -d qdrant` → exit 0; Qdrant reached `healthy` after
    5.73 seconds. Healthcheck exit 0 with output `all shards are ready`;
    `/readyz` returned HTTP 200 (`all shards are ready`) and `/healthz`
    returned HTTP 200 (`healthz check passed`).
  - Focused offline configuration tests: `docker run --rm --network none
    ai-customer-support-t274:local python -m pytest
    tests/rag/vector_storage/test_configuration.py -q` → 6 passed, exit 0.
  - Focused configuration tests with `--env-file .env` → 6 passed, exit 0.
  - Full regression: `docker run --rm --network ai-customer-support_default
    --add-host host.docker.internal:host-gateway --env-file .env
    ai-customer-support-t274:local python -m pytest tests -q` → 970 passed,
    7 skipped, exit 0. The 7 skips are the 4 unchanged environment-conditional
    ingestion permission fixtures plus the 3 opt-in live embedding conformance
    tests.
  - Startup boundary: an in-image `TestClient` run with `--network none`,
    `--env-file .env`, and `socket.socket.connect`, `socket.create_connection`,
    and `QdrantClient.__init__` all replaced by failing stubs → application
    startup completed; `/health` returned HTTP 200 `{"status": "ok"}`;
    `chunking_service` and `embedding_service` were present and no
    `vector_store` was constructed. No Qdrant network I/O occurred.
  - Compose runtime: `docker compose build api` → exit 0; `docker compose up
    -d api` reported Postgres and Qdrant `Healthy` before starting the API, and
    `GET /health` returned HTTP 200 `{"status": "ok"}`. The API and Qdrant
    containers were stopped afterward; the pre-existing PostgreSQL container
    was left running and healthy.
  - `git diff --check` → clean, exit 0.
  - Correction during verification: the first full-regression run failed
    `test_qdrant_url_remains_required` because `QDRANT_URL` from `--env-file`
    satisfied the "required" field through the process environment. The test
    now removes `QDRANT_URL`/`qdrant_url` with `monkeypatch`; focused and full
    suites were rerun successfully. No production code changed for this
    correction.
- Outcome: T274 acceptance criteria in §7.3, §7.4, §11, and the T274 task
  breakdown are met. The pinned custom Qdrant runtime, readiness healthcheck,
  Compose `service_healthy` dependency, optional API-key setting, and
  configuration tests are present; FastAPI startup remains free of Qdrant
  network I/O and `/health` remains independent. T274 is closed. T275, T276,
  T277, and T278 were subsequently implemented, verified, and closed as recorded
  above.

## Previously Completed Task — T273
- Task: T273 — Qdrant client adapter and exception normalization
- Commit: `fdff9c5afa71dfd96befad72359bc0e35930a036`
  (`feat(rag): add qdrant client adapter and exception normalization`),
  committed and pushed directly to `master`
- Scope delivered: pinned `qdrant-client==1.20.0`; Qdrant client adapter
  behind the application-owned `VectorStore` protocol; explicit client
  configuration and 10-second per-attempt timeout; SDK/application exception
  normalization, including wrapped HTTPX causes and both 429 paths; dedicated
  bounded vector-storage retry policy with at most 3 total attempts, 0.5-second
  base delay, 8-second maximum delay, and Full Jitter. Sleep and randomness are
  injectable for deterministic offline tests. No business lifecycle
  orchestration, startup network I/O, Docker infrastructure, or T274 settings
  work was introduced.
- Verification recorded for T273: focused vector-storage suite — 149 passed;
  full regression — 964 passed, 7 skipped. The implementation commit is
  `fdff9c5afa71dfd96befad72359bc0e35930a036`. No Qdrant startup connectivity
  check or generation lifecycle operations were added.
- Outcome: T273 acceptance criteria are met and the task is closed. T274 —
  Qdrant container infrastructure and application configuration — was
  subsequently implemented and verified; it is closed and recorded above.

## Previously Completed Task — T272
- Task: T272 — Vector storage contracts and application error taxonomy
- Commit: `2aed1a8eaa6a98f207feacce7599f7a7e781f461`
  (`fix(rag): align vector storage contracts and tests`); T272 also includes the
  preceding contracts/tests commits on `feature/t272-vector-storage-contracts`
  (`4ceb964`, `60c3a36`, `446d0c9`, `56c5fbd`, `9573f89`, `4196762`, `2f3798c`,
  `e9c8c06`, `58e7f8a`, `bfcdfc9`, `9c85e15`, `b00d475`). This project state
  record follows in a separate documentation commit
- Scope delivered: new `src/app/rag/vector_storage/` package with `contracts.py`,
  `exceptions.py`, `identity.py`, and `__init__.py`; new
  `tests/rag/vector_storage/` package with `test_contracts.py`, `test_errors.py`,
  and `test_identity.py`. No Qdrant SDK, network client, settings,
  infrastructure, persistence, endpoint, composition, or retrieval code was
  added or changed
- Contract implemented: frozen application DTOs for create generation, upsert
  points, verify generation, activate generation, generation info, and delete
  generation exactly as specified in §7.1, including fixed single-batch limits
  (1–64), 768-dimensional finite non-boolean vectors, exact eleven-field payload
  validation, required `chunk_id` equality, derived collection names, fixed
  `Cosine` distance results, and success-only result construction. The
  `VectorStore` protocol exposes the seven approved operations; `search` remains
  a reserved interface operation with no retrieval behavior. Application error
  taxonomy exposes all nine stable §9 codes with retryability metadata; build
  and activation failures preserve underlying retryability and cause. UUIDv5
  point identity uses the fixed project namespace
  `452d7fec-5a06-47c6-801d-eb0363eec5c4` and the original `chunk_id`; the
  canonical SHA-256 helper uses the approved sorted-compact UTF-8 JSON encoding
- Verification (2026-11-03; image `ai-customer-support-t272:local`, ID
  `sha256:2aec8aeb3cc1bb7c88144ae9abc8041d6d7e57647c6a0924c45624734abb7e2e`;
  no repository bind mount in image verification runs):
  - Build: `docker build -t ai-customer-support-t272:local .` → exit 0
  - Focused offline suite: `docker run --rm --network none
    ai-customer-support-t272:local python -m pytest tests/rag/vector_storage -q`
    → 63 passed, exit 0
  - Full regression: `docker run --rm --network ai-customer-support_default
    --add-host host.docker.internal:host-gateway --env-file .env
    ai-customer-support-t272:local python -m pytest tests -q` → 878 passed,
    7 skipped, exit 0. The 7 skips are the 4 unchanged
    environment-conditional ingestion permission fixtures plus the 3 opt-in
    live embedding conformance tests. No repository bind mount was used
  - Static import scan: the new package imports only Python standard-library
    modules and its own `app.rag.vector_storage` modules; no Qdrant, HTTPX,
    SQLAlchemy, psycopg, FastAPI, settings, persistence, or retrieval import
  - Correction during verification: the renamed error module test import was
    updated from the deleted `errors` module to `exceptions`; the batch-limit
    fixture now constructs 64 unique points; `CollectionInfo` now enforces the
    derived collection name and fixed `Cosine` distance, with boundary tests
  - `git diff --check`: clean, exit 0; the implementation diff is limited to the
    approved T272 package and focused tests
- Outcome: T272 acceptance criteria in the approved task breakdown are met. The
  application-owned vector storage contracts, point identity, protocol, and
  normalized error taxonomy exist with focused tests, and no Qdrant I/O,
  configuration, persistence, or retrieval behavior was introduced. T272 is
  closed; T273 has since been completed as recorded above.

## Previously Completed Task — T271 (composition-root wiring)
- Task: T271 — Composition-root wiring and Docker image verification
- Commit: `77f610da76fd67392dfb504303372123f596a56a`
  (`feat(rag): wire embedding service composition root`); this project state
  record follows in a separate documentation commit
- Scope delivered: new `src/app/rag/embeddings/composition.py` with
  `build_embedding_service(settings)`; `src/app/main.py` startup lifespan
  constructs the service and exposes it through `app.state.embedding_service`;
  new `tests/rag/embeddings/test_composition.py`. No endpoint, consumer,
  retrieval, Qdrant, persistence, metadata, DI framework, adapter, service,
  retry, settings, chunking, ingestion, LLM, domain, Dockerfile, or dependency
  code was added or changed
- Contract implemented: the factory constructs one
  `OllamaEmbeddingProvider(base_url=settings.ollama_url)` (approved D-6) and
  injects it into `EmbeddingService.from_settings(settings, provider)`. The
  service is constructed once per application process in the startup lifespan.
  The adapter receives the existing `OLLAMA_URL` setting explicitly; no
  competing setting or rename was introduced. The pinned provider/model
  identity and provisional dimension come from the contracts and adapter
- Verification (2026-10-25; image `ai-customer-support-t271:local`, ID
  `sha256:f21276c083890b483bac9bddbc430a29352f77eee58f04aa1197281f2add8d10`;
  no repository bind mount in image verification runs):
  - Build: `docker build -t ai-customer-support-t271:local .` → exit 0
  - Focused offline suite: `docker run --rm --network none
    ai-customer-support-t271:local python -m pytest tests/rag/embeddings -q` →
    303 passed, 3 skipped, exit 0
  - Full regression: `docker run --rm --network ai-customer-support_default
    --add-host host.docker.internal:host-gateway --env-file .env
    ai-customer-support-t271:local python -m pytest tests -q` → 815 passed,
    7 skipped, exit 0. Networking was required for PostgreSQL and the live
    Ollama integration test; the 7 skips are the 4 unchanged
    environment-conditional ingestion permission fixtures plus the 3 opt-in
    live embedding conformance tests. No repository bind mount was used
  - In-image startup without a bind mount and with `--network none`:
    `TestClient(app.main.app)` constructed `EmbeddingService` with
    `ollama:nomic-embed-text:v1.5`, dimension `768`, and `GET /health` returned
    `{"status": "ok"}`, exit 0
  - `git diff --cached --check`: clean, exit 0; the implementation diff is
    limited to the composition root, startup wiring, and composition tests
- Outcome: T271 acceptance criteria in §13 are met. The production embedding
  service is constructed once per process from settings, receives the approved
  base URL explicitly, and is exposed through `app.state.embedding_service`.
  No endpoint, consumer, retrieval, persistence, or DI framework was added. The
  approved T267–T271 sequence is complete. No next implementation task was
  started; the next SDD step is the RAG vector storage/retrieval specification
  gate.

## Previously Completed Task — T270 (live conformance)
- Task: T270 — Live Ollama conformance, dimension verification, regression, and
  closure
- Commit: `95eb8ed1a1a29c5701dcb849c90c353673f2ba70`
  (`test(rag): add live ollama embedding conformance evidence`); this project
  state record follows in a separate documentation commit
- Scope delivered: new `tests/rag/embeddings/test_ollama_conformance.py`; this
  project-state record. No production, adapter, service, retry, settings,
  composition-root, endpoint, persistence, Qdrant, metadata-client, chunking,
  ingestion, LLM, domain, Dockerfile, or dependency code was added or changed
- Contract implemented: the live suite is opt-in behind `RUN_LIVE_OLLAMA=1`
  (D-5) and is skipped in the default and offline focused suites. It reads the
  existing `OLLAMA_URL` setting (D-6) with a `http://localhost:11434` fallback,
  records the model entry reported by `GET /api/tags`, and records the raw
  `POST /api/embed` response model and measured dimension. It asserts the
  response model equals `nomic-embed-text:v1.5`, the observed dimension equals
  `PROVISIONAL_EMBEDDING_DIMENSION`, and every returned value is finite. A
  third test exercises `OllamaEmbeddingProvider` against the live model. The
  digest is recorded verbatim as evidence only; no test or document claims
  runtime digest verification
- Live evidence (2026-10-25; host Ollama 0.33.2; model pulled locally):
  - Metadata command: `curl -s http://localhost:11434/api/tags`
  - Served model name: `nomic-embed-text:v1.5`
  - Served digest (verbatim):
    `0a109f422b47e3a30ba2b10eca18548e944e8a23073ee3f3e947efcf3c45e59f`
  - Reported details: `family=nomic-bert`, `parameter_size=137M`,
    `quantization_level=F16`, `context_length=2048`, `embedding_length=768`,
    `size=274302450`, `capabilities=["embedding"]`
  - Response `model`: `nomic-embed-text:v1.5`
  - Observed dimension: `768` (three vectors; 2,304 values total), all finite
  - Result: `768` equals the provisional expected dimension and is confirmed by
    live measurement; no specification amendment is required
- Verification (2026-10-25; image `ai-customer-support-t270:local`, ID
  `sha256:27dc10ce59319cf3f9ccda4b1d45558d3f6efb1cedc5f670538c08e2417e7ee4`;
  no repository bind mount in image verification runs):
  - Build: `docker build -t ai-customer-support-t270:local .` → exit 0
  - Live conformance: `docker run --rm --network ai-customer-support_default
    --add-host host.docker.internal:host-gateway --env-file .env
    -e RUN_LIVE_OLLAMA=1 ai-customer-support-t270:local python -m pytest
    tests/rag/embeddings/test_ollama_conformance.py -q -s` → 3 passed, exit 0
  - Focused offline suite: `docker run --rm --network none
    ai-customer-support-t270:local python -m pytest tests/rag/embeddings -q` →
    300 passed, 3 skipped, exit 0
  - Full regression: `docker run --rm --network ai-customer-support_default
    --add-host host.docker.internal:host-gateway --env-file .env
    ai-customer-support-t270:local python -m pytest tests -q` → 812 passed,
    7 skipped, exit 0. Networking was required for PostgreSQL and the live
    Ollama integration test; the 7 skips are the 4 unchanged
    environment-conditional ingestion permission fixtures plus the 3 opt-in
    live embedding conformance tests. No repository bind mount was used
  - `git diff --cached --check`: clean, exit 0; the implementation diff is
    limited to the new conformance test file
- Outcome: T270 acceptance criteria in §11.4, §12, and §13 are met. The live
  model name, response model, dimension, and digest are recorded as evidence;
  the observed dimension matches `768`, so no amendment is required; the
  offline and full suites pass; and no runtime digest verification is claimed.
  No next implementation task was started; T271 is the single next authorized
  task.

## Previously Completed Task — T269 (embedding service)
- Task: T269 — Embedding service, batching, ordering, validation, retries, and
  settings integration
- Commit: `3d756db1dc484dcc63a0cb6d0c00652bc6e5cf38`
  (`feat(rag): add embedding service and retry policy`); this project state
  record follows in a separate documentation commit
- Scope delivered: new `src/app/rag/embeddings/service.py` and
  `src/app/rag/embeddings/retry.py`; additive `embedding_*` settings in
  `src/app/core/config.py`; `.env.example`; and
  `tests/rag/embeddings/test_service.py` and `test_retry.py`. No composition
  root, startup wiring, endpoint, persistence, Qdrant, metadata client,
  provider-adapter, chunking, ingestion, LLM, or domain code was added or
  changed
- Contract implemented: `EmbeddingService(provider, config=None, batch_size=16,
  timeout=30.0, retry_policy=None, sleep=None)` builds one effective
  `EmbeddingConfig`, validates `provider.identity` against
  `f"{config.provider}:{config.model}"`, validates positive `batch_size` and
  `timeout`, and accepts only the embeddings-local policy. `embed_chunks`
  rejects duplicate `chunk_id` values before any provider call, returns an empty
  `EmbeddingResult` for empty input without calling the provider, prepends
  `search_document: ` without modifying chunk text, splits consecutive batches,
  preserves input order across batches, copies chunk provenance into each
  `ChunkEmbedding`, and aborts the whole run on the first failed batch.
  Service-layer validation raises `EmbeddingResponseError` with reasons
  `empty_embeddings`, `count_mismatch`, `dimension_mismatch`, and
  `non_finite_value`; provider response errors retain their reason code.
  Provider errors are normalized by explicit type, `EmbeddingError` passes
  through un-re-normalized, unexpected exceptions become
  `EmbeddingUnexpectedError` with the original cause, and `CancelledError` is
  not swallowed. Retries apply only to connection, timeout, rate-limit, and
  unavailable application errors; attempts are bounded to `1 + max_retries`;
  backoff is bounded exponential with injectable sleep and is separate from the
  per-attempt timeout; no overall deadline is introduced. Successful and failed
  calls report the aggregate `retry_count` defined in §8.7, including retries
  spent in earlier successful batches and excluding the terminal attempt.
  `EmbeddingRetryPolicy` is embeddings-local (approved D-3) with defaults
  `2 / 0.5 / 8.0 / 0.0` and mirrors the approved LLM validation and delay
  semantics without importing `app.llm`. `from_settings` reads only
  `embedding_*` values and does not call `get_settings()`. Settings are
  `embedding_batch_size` (16, `gt=0`), `embedding_timeout_seconds` (30.0,
  `gt=0`), `embedding_max_retries` (2, `ge=0`), `embedding_retry_base_delay`
  (0.5, `ge=0`), `embedding_retry_max_delay` (8.0, `ge=0`), and
  `embedding_retry_jitter` (0.0, `ge=0`), with `max_delay >= base_delay`
  enforced at settings construction
- Verification (2026-10-25; image `ai-customer-support-t269:local`, ID
  `sha256:858b6f2c2397e7fa02378555871090a1ef6bc6bc29b53d668a18fe5de37c3fa5`;
  no repository bind mount in image verification runs):
  - Build: `docker build -t ai-customer-support-t269:local .` → exit 0
  - Focused offline suite: `docker run --rm --network none
    ai-customer-support-t269:local python -m pytest tests/rag/embeddings -q` →
    300 passed, exit 0
  - Adjacent RAG suite: `pytest tests/rag/chunking tests/rag/ingestion
    tests/rag/embeddings` with `--network none` → 670 passed, 4 skipped, exit 0
  - Full regression: `docker run --rm --network ai-customer-support_default
    --add-host host.docker.internal:host-gateway --env-file .env
    ai-customer-support-t269:local python -m pytest tests -q` → 812 passed,
    4 skipped, exit 0. Networking was required for PostgreSQL and the live
    Ollama integration test; no repository bind mount was used
  - Static import scan: the service and retry modules import no `app.llm`,
    Qdrant, SQLAlchemy, psycopg, FastAPI endpoint, or persistence module; the
    test suite parses both modules with `ast` and asserts the approved boundary
  - No-write test: the service path completes with `builtins.open`,
    `Path.write_text`, and `Path.write_bytes` replaced by failing stubs
  - `git diff --check`: clean, exit 0; the implementation diff is limited to
    the six T269 files
- Outcome: T269 acceptance criteria in §11.3, §12, and §13 are met. The
  embedding boundary now has an ordered, validated, bounded-retry service and
  embeddings-local retry policy wired to additive settings. No next
  implementation task was started; T270 is the single next authorized task.

## Previously Completed Task — T268 (Ollama embedding adapter)
- Task: T268 — Ollama embedding adapter and offline HTTP-mock tests
- Commit: `b66d3c1d01efe758707e51af59d1a133f4451ac4`
  (`feat(rag): add ollama embedding adapter`); this project state record follows
  in a separate documentation commit
- Scope delivered: new `src/app/rag/embeddings/providers/ollama.py` with
  `OllamaEmbeddingProvider`, and
  `tests/rag/embeddings/test_ollama_provider.py`. No service, batching, retry,
  settings, composition-root, endpoint, persistence, metadata-client, or
  `app.llm` code was added
- Adapter contract implemented: explicit `base_url` supplied by the composition
  root (no environment read, approved D-6); pinned identity
  `ollama:nomic-embed-text:v1.5`; `POST {base_url}/api/embed` with exactly
  `model` and `input`; input array order preserved with no prefixing or
  truncation; per-attempt `timeout`; response `model` must be a string equal to
  the pinned tag; `embeddings` must be a JSON array whose vectors contain only
  JSON numbers; empty `embeddings` is structurally valid and returned for
  service-level handling; stable reasons `invalid_json`, `malformed_response`,
  and `missing_embeddings`; Ollama status mapping 429 → rate limit, 401/403 →
  authentication, 400/422 → invalid request, 404 → model not found, 5xx →
  unavailable, other → generic HTTP; connection, timeout, and other transport
  failures normalize to provider types. The adapter calls no `/api/tags` or
  `/api/show`, exposes no digest field, makes no digest-verification claim, and
  does not validate count, dimension, or finiteness (service invariants)
- Verification (2026-10-25; image `ai-customer-support-t268:local`, ID
  `sha256:258ccc131af4c87b4cd2a7714a57299f811a5fa39dfbb1c6dc7b4bf740c96ed0`;
  no repository bind mount in image verification runs):
  - Build: `docker build -t ai-customer-support-t268:local .` → exit 0
  - Focused offline suite: `docker run --rm --network none
    ai-customer-support-t268:local python -m pytest tests/rag/embeddings -q` →
    221 passed, exit 0
  - Adjacent RAG suite: `pytest tests/rag/chunking tests/rag/ingestion
    tests/rag/embeddings` → 591 passed, 4 skipped, exit 0
  - Full regression: `docker run --rm --network ai-customer-support_default
    --add-host host.docker.internal:host-gateway --env-file .env
    ai-customer-support-t268:local python -m pytest tests -q` → 733 passed,
    4 skipped, exit 0. Networking was required for PostgreSQL and the live
    Ollama integration test; no repository bind mount was used
  - Static import scan: the adapter imports only `json`, `typing`, `httpx`, and
    `app.rag.embeddings` modules; no `app.llm`, Qdrant, SQLAlchemy, psycopg,
    FastAPI, persistence, or metadata endpoint reference
  - `git diff --check`: clean, exit 0; the implementation diff is limited to
    the two T268 files
- Outcome: T268 acceptance criteria in §11.2 and §13 are met. The provider
  boundary now implements the approved `/api/embed` contract with offline
  `httpx.MockTransport` coverage and no metadata or digest behavior. No next
  implementation task was started; T269 is the single next authorized task.

## Previously Completed Task — T267 (embedding contracts)
- Task: T267 — Embedding contracts, identity, configuration, and error taxonomy
- Commit: `a22411eb4b41fc84884a890dcb528f1722893e09`
  (`feat(rag): add embedding contracts and error taxonomy`); this project state
  record follows in a separate documentation commit
- Scope delivered: new `src/app/rag/embeddings/` package with `contracts.py`,
  `exceptions.py`, `providers/base.py`, and `providers/exceptions.py`, plus
  `tests/rag/embeddings/test_contracts.py` and `test_errors.py`. No HTTP,
  service, retry, settings, persistence, Qdrant, database, endpoint, or
  composition-root code was added
- Contract implemented: frozen `EmbeddingConfig`, `ChunkEmbedding`, and
  `EmbeddingResult` with construction-path validation; `EmbeddingConfig`
  defaults and pinned constants for provider `ollama`, model
  `nomic-embed-text:v1.5`, provisional dimension `768`, prefixes
  `search_document: ` and `search_query: `, normalization `none`, and
  algorithm version `embeddings-v1`; deterministic lowercase SHA-256
  `config_id` over the canonical JSON payload with `sort_keys=True`,
  separators `(",", ":")`, `ensure_ascii=False`, and UTF-8; no served digest or
  operational setting is part of the identity; provider and application error
  taxonomies with `category`/`retryable`/`retry_count`; explicit
  provider-to-application mapping preserving response reason codes and
  `__cause__`
- Verification (2026-10-25; image `ai-customer-support-t267:local`, ID
  `sha256:922e1447fc11dc28d9206e18e426fb4fbfaf6056e4ed397d2eef5fa86edb38df`;
  no repository bind mount in image verification runs):
  - Focused offline suite: `docker run --rm --network none
    ai-customer-support-t267:local python -m pytest tests/rag/embeddings -q` →
    175 passed, exit 0
  - Adjacent RAG regression: `pytest tests/rag/chunking tests/rag/ingestion` →
    370 passed, 4 skipped, exit 0 (repository mounted for this iteration run)
  - Full regression: `docker run --rm --network ai-customer-support_default
    --add-host host.docker.internal:host-gateway --env-file .env
    ai-customer-support-t267:local python -m pytest tests -q` → 687 passed,
    4 skipped, exit 0. Networking was required for PostgreSQL and the live
    Ollama integration test; no repository bind mount was used
  - Alembic: `alembic upgrade head` in the image exited 0
  - Static import scan: no `httpx`, `app.llm`, SQLAlchemy, psycopg, FastAPI,
    Qdrant, or persistence import under the new embeddings package
  - `git diff --check`: clean, exit 0; the implementation diff is limited to
    the T267 file scope
- Outcome: T267 acceptance criteria in §11.1 and §13 are met. The embedding
  boundary now has immutable contracts, deterministic identity, pinned
  constants, and a complete tested error taxonomy. No next implementation task
  was started; T268 is the single next authorized task.

## Previously Completed Task — T266 (chunking composition-root wiring)
- Task: T266 — Chunking composition-root wiring
- Commit: 35e869b (`feat(rag): wire chunking composition root`); this project
  state record follows in a separate documentation commit
- Scope delivered: new `src/app/rag/chunking/composition.py` with
  `build_chunking_service(settings)`; `src/app/main.py` startup lifespan
  constructs the service and exposes it through `app.state.chunking_service`;
  canonical `app` import root across `src/`, `tests/`, and `migrations/`; the
  `Dockerfile` runtime entry point is now `uvicorn app.main:app`; new
  `tests/rag/chunking/test_composition.py`. No ingestion endpoint, new consumer,
  dependency-injection framework, runtime download, or environment-based
  tokenizer identity override was added
- Contract implemented: the factory constructs one
  `NomicEmbedTextTokenizer` from the pinned local asset and injects it into
  `ChunkingService.from_settings(settings, tokenizer)`. Chunk sizes come from
  `Settings`; the adapter supplies the pinned tokenizer identity. The service is
  constructed once per application process in the startup lifespan
- Image: `ai-customer-support-t266:local`, ID
  `sha256:45b21c159abee3122fb91a393dc58ae2f0ca7275b3ca313ab3d4393d0b494a26`
- Verification (2026-10-24; no repository bind mount in any image run):
  - Build: `docker build -t ai-customer-support-t266:local .` → exit 0
  - Packaged asset: `docker run --rm --network none
    ai-customer-support-t266:local sha256sum
    /app/assets/tokenizers/nomic-embed-text-v1.5/tokenizer.json` →
    `d241a60d5e8f04cc1b2b3e9ef7a4921b27bf526d9f6050ab90f9267a1f9e5c66`, exit
    0
  - Composition factory in the image with `--network none`: the reported
    identity equals the approved identity, and a real `KnowledgeDocument`
    chunked into 1 chunk / 20 tokens, exit 0
  - Focused offline suite: `docker run --rm --network none
    ai-customer-support-t266:local python -m pytest tests/rag/chunking -q` →
    270 passed, exit 0
  - Full regression: `docker run --rm --network ai-customer-support_default
    --add-host host.docker.internal:host-gateway --env-file .env
    ai-customer-support-t266:local python -m pytest tests -q` → 512 passed,
    4 skipped, exit 0. Networking was required for PostgreSQL and the live
    Ollama integration test; no repository bind mount was used
  - Runtime entry point: `uvicorn app.main:app` started from the image with
    `--network none --env-file .env`; application startup completed, `GET
    /health` returned `{"status":"ok"}` with HTTP 200, and shutdown was clean
  - Alembic after import-root standardization: `docker run --rm --network
    ai-customer-support_default --env-file .env ai-customer-support-t266:local
    alembic upgrade head` → exit 0
  - `git diff --check`: clean, exit 0; the implementation diff is limited to
    T266 scope
- Outcome: T266 acceptance criteria in §15 and §20.2 are met. The production
  chunking path constructs and uses the approved adapter, and `app.state`
  exposes the composed service. Chunking is production-ready. No next
  implementation task is approved; the next SDD step is the Phase 4 embeddings
  specification gate, which has not started

## Previously Completed Task — T265 (Docker tokenizer asset packaging)
- Task: T265 — Docker tokenizer asset packaging
- Commit: d126cb7 (`feat(docker): package pinned tokenizer asset`)
- Scope delivered: `Dockerfile` explicitly copies the pinned
  `assets/tokenizers/nomic-embed-text-v1.5/tokenizer.json` to
  `/app/assets/tokenizers/nomic-embed-text-v1.5/tokenizer.json`. It also copies
  `.env.example` as a test fixture required by
  `tests/rag/chunking/test_service.py` when the focused suite runs inside the
  image. No adapter, application, test, migration, or specification code
  changed
- Image: `ai-customer-support-t265:local`, ID
  `sha256:5ec4597909346ad1382cdcb5afcba496b1cd69368f8a9ff7d28282ad822ee0ee`
- Verification (2026-10-24; no repository bind mount in any image run):
  - Build exit 0; packaged asset SHA-256
    `d241a60d5e8f04cc1b2b3e9ef7a4921b27bf526d9f6050ab90f9267a1f9e5c66` at the
    adapter path; `default_repo_root()` reported `/app`
  - The adapter reported the approved identity, and the fixed sample
    `"Refunds are processed within 5-7 business days."` produced 11 token spans
    that partition the source
  - Focused offline suite: 265 passed, exit 0
  - Full regression: 507 passed, 4 skipped, exit 0
  - `git diff --check`: clean, exit 0
- Outcome: T265 acceptance criteria in §15 were met, and T266 is now complete

## Previously Completed Task — T264 (final integration verification and closure)
- Task: T264 — Final integration verification and closure
- Commit: this documentation-only closure commit (`docs: record T264 closure in
  project state`); the SHA is recorded in Git history
- Scope delivered: no feature code; this closure record in
  `specs/project-state.md` only. No implementation, test, Dockerfile, or
  unrelated specification changes
- Verification (2026-10-24; Docker image `ai-customer-support-api:latest`;
  HEAD `fbc047a292be615014df74933bef2284d783775c`):
  - Scope audit: `git diff 9312b3f 0e5af08 -- src/ tests/ requirements.txt`
    contains only `tokenizer_adapter.py`, its tests, and the approved
    `tokenizers==0.23.3` pin. `git diff 36b4522 HEAD` shows no changes under
    `src/app/llm`, `src/app/domain`, `src/app/infrastructure`, or
    `src/app/rag/ingestion`; the only `src/app/core/config.py` change is the
    approved additive T262 chunking settings
  - Adapter review: satisfies §5 — loads the local asset, computes SHA-256 from
    the parsed bytes, verifies code-point offsets before normalization, requires
    truncation and padding to be disabled without mutating the configuration,
    disables special tokens per call, and imports no network or Hub modules
  - Asset: 711,396 bytes; SHA-256
    `d241a60d5e8f04cc1b2b3e9ef7a4921b27bf526d9f6050ab90f9267a1f9e5c66`
  - Identity measured with networking disabled:
    `tokenizers:0.23.3:nomic-ai/nomic-embed-text-v1.5@e9b6763023c676ca8431644204f50c2b100d9aab:d241a60d5e8f04cc1b2b3e9ef7a4921b27bf526d9f6050ab90f9267a1f9e5c66`
  - Focused offline suite: `docker run --rm --network none -v "$PWD:/app" -w
    /app -e PYTHONPATH=/app/src ai-customer-support-api:latest python -m pytest
    tests/rag/chunking -q` → 265 passed, exit 0
  - Adapter conformance offline: same command limited to
    `tests/rag/chunking/test_tokenizer_adapter.py` → 30 passed, exit 0
  - PostgreSQL readiness: `docker compose up -d postgres` reported healthy;
    `docker compose run --rm --no-deps api alembic upgrade head` exited 0
  - Full regression: `docker compose run --rm --no-deps api python -m pytest
    tests -q` → 507 passed, 4 skipped, exit 0 (the skips are the unchanged
    environment-conditional ingestion permission fixtures)
  - `git diff --check`: clean, exit 0; working tree clean before the closure
    edit
- Outcome: all T264 acceptance criteria in §15 pass. The committed T263
  implementation is verified against §5, §14.2, §15, and §20; no defect was
  found and no implementation code was changed. T265 was the sole next task at
  that time

## Previously Completed Task — T263 (production tokenizer adapter)
- Commit: `0e5af08dc6c8ec3375a0361836e9d7e0c7196c31`
  (`feat(rag): add pinned tokenizer adapter`)
- Scope delivered: `src/app/rag/chunking/tokenizer_adapter.py`; the approved
  `tokenizers==0.23.3` dependency declaration; the vendored
  `assets/tokenizers/nomic-embed-text-v1.5/tokenizer.json`; and
  `tests/rag/chunking/test_tokenizer_adapter.py`, plus the targeted
  specification/status reconciliation. No changes outside the approved T263
  file scope
- Contract implemented: the adapter loads the pinned local asset, computes the
  full SHA-256 from the same bytes it parses, verifies code-point offsets
  before using the existing `normalize_spans` helpers, requires truncation and
  padding to be disabled without mutating the loaded configuration, and
  disables special-token insertion per call. Identity:
  `tokenizers:0.23.3:nomic-ai/nomic-embed-text-v1.5@e9b6763023c676ca8431644204f50c2b100d9aab:d241a60d5e8f04cc1b2b3e9ef7a4921b27bf526d9f6050ab90f9267a1f9e5c66`.
  The vendored asset is 711,396 bytes with SHA-256
  `d241a60d5e8f04cc1b2b3e9ef7a4921b27bf526d9f6050ab90f9267a1f9e5c66`.
  Input-length compatibility is `500 + 4 prefix + 2 special = 506 <= 2048`
- Verification at implementation time:
  - Adapter tests: 30 passed
  - Focused chunking suite: 265 passed (`pytest tests/rag/chunking`)
  - Full regression: 507 passed, 4 skipped (`pytest tests`; the skips are the
    unchanged environment-conditional ingestion permission fixtures)
  - Adapter tests with networking disabled: 30 passed
  - `git diff --check`: clean; working tree clean after the commit
- Outcome: T263 acceptance criteria and specification test 19 were met; T264
  subsequently verified closure

## Previously Completed Task — T262 (configuration and chunking service)
- Commit: 68dbf55 (implementation; this project-state record follows in a
  separate documentation commit)
- Scope delivered: `src/app/rag/chunking/service.py`; additive chunking fields
  and cross-field validation in `src/app/core/config.py`; `.env.example`;
  `tests/rag/chunking/test_service.py`; no changes outside T262 file scope
- Contract implemented: `knowledge_chunk_max_tokens` defaults to 500 with
  `gt=0`; `knowledge_chunk_overlap_tokens` defaults to 75 with `ge=0`;
  `Settings` rejects `overlap_tokens >= max_tokens` at construction.
  `ChunkingService` builds one effective `ChunkingConfig` from explicit values
  and the tokenizer identity, supports `from_settings(settings, tokenizer)`
  without reading global settings, rejects duplicate
  `(source_path, document_id)` pairs before chunking, preserves zero-chunk
  documents, and aggregates deterministically through `ChunkingResult`.
- Verification:
  - Focused: 235 passed (`pytest tests/rag/chunking`)
  - Full regression: 477 passed, 4 skipped (`pytest tests` with PostgreSQL
    running; the skips are the unchanged environment-conditional ingestion
    permission fixtures)
  - `git diff --check`: clean; no changes outside T262 file scope
  - Service-level tests 12, 13, 15, 17, and 18 pass, plus settings validation
    and non-eager settings composition
- Outcome: T262 acceptance criteria in §9 and §15 are met

## Approved Decision — Embedding and tokenizer (T263 prerequisite)
> Historical snapshot at the time of the embedding/tokenizer decision approval
> (2026-10-23). It is preserved as decision history and does not describe the
> current T263 state; see `## Current Position`, `## Current Task`, and the T263
> entry under `## Verified Findings`.
- Task: Approve the embedding provider/model and production tokenizer decision
  (specification/decision gate; documentation only)
- Commit: this documentation commit (`docs(rag): approve embedding tokenizer
  decision`); SHA is recorded in Git history
- Scope delivered: `specs/rag/embedding-tokenizer-decision.md`; targeted updates
  to §5.7, §17, and the task-breakdown note in
  `specs/rag/knowledge-document-chunking.md`; this state record. No application
  code, tests, dependencies, model pulls, or tokenizer assets
- Decision recorded: Ollama serving model `nomic-embed-text:v1.5`;
  tokenizer `tokenizers==0.23.3`; repository
  `nomic-ai/nomic-embed-text-v1.5` at revision
  `e9b6763023c676ca8431644204f50c2b100d9aab`; asset `tokenizer.json`;
  identity format
  `tokenizers:<lib_version>:<model_id>@<revision_sha>:<sha256(tokenizer.json)>`
  with `model_id` denoting the tokenizer/model repository, not the Ollama
  serving tag. Runtime is a local tokenizer runtime with no runtime network
  access or downloads; dependency installation is normal development setup
- Remaining prerequisites for T263: vendor the asset from the pinned revision
  and compute its full SHA-256; add the approved dependency pin at
  implementation time; evidence `500 + prefix + special` tokens against the
  conservative 2048-token limit; evidence local runtime behavior; authorize and
  execute T263 in a separate session
- Outcome at approval time: the T263 approval prerequisite was met. T263 was
  not complete and had not started; the context-limit compatibility check and
  local runtime behavior had not been tested or claimed

## Previously Completed Task — T261 (boundary selection and assembly)
- Task: T261 — Token-aware boundary selection and chunk assembly
- Commit: f9030d3 (state record c61676a)
- Scope delivered: `src/app/rag/chunking/chunker.py` and
  `tests/rag/chunking/test_chunker.py` with deterministic fixture tokenizers
- Contract implemented: `chunk_document` follows §6 (token window, rightmost
  paragraph → sentence → word boundary, hard cut, bounded overlap, forward
  progress); exact source slices and token indexes via `Chunk.build`; empty and
  whitespace-only documents short-circuit with zero tokens and zero chunks
  without calling the tokenizer; spans validated and normalized per §5
- Verification: focused 199 passed (`pytest tests/rag/chunking`); full
  regression 441 passed, 4 skipped (`pytest tests`); `git diff --check` clean
- Outcome: T261 acceptance criteria and tests 3–15 and 18 pass in addition to
  the T260 tests

## Previously Completed Task — T260 (chunking contracts)
- Task: T260 — Contracts, configuration identity, and tokenizer protocol
- Commit: 8721376 (state record 6262d5a)
- Scope delivered: `src/app/rag/chunking/` contracts, configuration/chunk ID
  formulas, tokenizer protocol, raw-span validation/normalization, and error
  taxonomy; `tests/rag/chunking/`
- Contract implemented: frozen `Chunk`, `DocumentChunking`, `ChunkingResult`,
  and `ChunkingConfig`; §7.4 invariants enforced on direct and built
  construction; canonical JSON SHA-256 configuration and chunk IDs per §8; §5
  span validation and normalization, including byte-to-code-point conversion
  with rejection of non-code-point byte boundaries; `ChunkingError` and
  `TokenizerContractError` with content-free messages
- Outcome: T260 acceptance criteria and tests 1, 2, 16, and 17 pass

## Previously Completed Task — Chunking specification approval
- Task: Day 26 — RAG Chunking Specification approval (specification gate;
  no feature code)
- Commit: 2bab0a1 (specification approval; state record 6d39a8e)
- Scope delivered: approved `specs/rag/knowledge-document-chunking.md`; no
  application, test, dependency, or environment changes
- Contract recorded: token-based chunking with 500-token default maximum and
  75-token default overlap; configuration ID covering tokenizer identity,
  algorithm version, maximum, and overlap; deterministic chunk IDs including
  `source_path`; exact source slices and Unicode code-point offsets;
  empty/whitespace documents represented with zero chunks; duplicate
  `(source_path, document_id)` pairs rejected; no minimum chunk size in V1
- Task breakdown recorded: T260–T264, with T263 blocked pending the separate
  embedding model/tokenizer decision
- Outcome: specification approved; T260–T264 remained unauthorized until a
  separate session
- Previously completed: T259 — Final integration verification and closure
  (RAG ingestion)

## Previously Completed Task — T259 (RAG ingestion closure)
- Task: T259 — Final integration verification and closure (RAG ingestion)
- Commit: 36b4522 (closure record; verification-only, no implementation changes)
- Scope delivered: no feature code; this closure record in
  `specs/project-state.md`
- Verification against §13 and §16:
  - Focused ingestion suite: 104 collected, 100 passed, 4 skipped
    (`pytest tests/rag/ingestion`; skips are the unreadable-root/subdirectory
    permission fixtures, which are environment-conditional under root)
  - Offline rerun with no network: 100 passed, 4 skipped
    (`docker run --network none ... pytest tests/rag/ingestion`), confirming the
    §12 suite is offline and environment-independent
  - Full regression: 242 passed, 4 skipped (`pytest tests`; includes the live
    Ollama integration test)
  - Docker root resolution: `docker compose run --rm api python -c "from
    app.rag.ingestion.paths import default_repo_root; print(default_repo_root())"`
    printed `/app`
  - §13 checklist: documents carry complete metadata; discovery, ordering, IDs,
    and counts are deterministic and repeatable; relative roots resolve against
    the repository root, not the working directory; IDs are SHA-256 of
    normalized UTF-8 bytes; the pipeline imports no network client and performs
    no writes; per-file failures are collected while structural failures raise;
    containment, size, and count limits report metadata only; every declared
    exception has a tested role
  - Change scope since the T254 record: only additive `src/app/rag/ingestion/`
    modules, their tests, additive `knowledge_*` settings, `.env.example`, and
    state documentation; LLM, domain, and database behavior unchanged
  - `git diff --check`: clean
- Outcome: the ingestion specification's acceptance criteria are met; no
  defect was found within approved scope.
- Previously completed: T258 — service, configuration, and root resolution
  (5da4f9d).

## Phase 3 Closure Record — LLM Service (closed)
- Task: Phase 3 acceptance verification (specification gate review, no feature code)
- Commit: 1278734 (state record; verification-only, no implementation changes)
- Scope verified: LLM Service, structured output, prompt management, error handling,
  retries, and token/cost tracking against their approved specifications
- Evidence:
  - Full suite: 142 passed (`pytest tests/`, includes live-Ollama integration
    `test_ollama_real_integration` which now passes; Ollama reachable)
  - LLM unit suite: 129 passed (`tests/llm --ignore=test_ollama_integration.py`)
  - Focused: 13 passed (`tests/llm/test_prompt_management.py`); 104 passed across
    prompt/structured-output/error-normalization/retry/cost/service files
  - `git diff --check`: clean; working tree clean (verification-only session,
    no implementation changes)
- Verified findings carried forward plus closure checks:
  - Provider abstraction holds: app depends on `LLMProvider` (`providers/base.py`);
    provider errors (`providers/exceptions.py`) never escape — normalized at
    `LLMService` boundary to `src/app/llm/exceptions.py` taxonomy; deterministic
    map with unclassified -> generic non-retryable `LLMError`
  - Structured output enforces 9 categories + 3 priorities (`StrEnum`,
    `strict=True`, `extra="forbid"`); `StructuredOutputParseError` distinct from
    `StructuredOutputValidationError`; whitespace-only summary rejected; no
    coercion; no validated object on failure
  - Prompt management uses stdlib `string.Template` + strict `substitute`;
    validates value types, then missing, then unexpected before rendering;
    path-traversal (absolute/`..`/escape) -> existing `InvalidPromptTemplateError`;
    shipped template `support_message_analysis.txt` (`$customer_message` only)
    matches `PROMPT_DEFINITIONS`
  - Retry/cost/config externalized in `src/app/core/config.py`
    (`llm_max_retries`, delays, `llm_pricing`, currency); service injects
    `RetryPolicy`/`CostCalculator`, never eagerly calls `get_settings()`
- Phase 3 is closed. No open Phase 3 acceptance items.

## Current Task
- No implementation task is in progress. T277 — Generation information and
  explicit deletion — is complete and verified on
  `feature/t277-generation-info-deletion` at
  `7c7f85550b7a5ec7dbb446c72a4d1c5e8217d7dc`
  (`fix(rag): preserve generation management error causes`), following the
  prepared implementation commit
  `0c0d7716b7b68a46687b7334b91e81519a23a2c0` and base master
  `1a5f431860b11c5419a9a1bb9ced88ac57cecc9e`.
- T277 delivered actual collection metadata inspection with exact point counts
  and active-alias membership, plus explicit inactive-generation deletion with
  existence and active-alias guards. Focused vector-storage tests: 190 passed;
  live Qdrant lifecycle integration passed; full regression: 1005 passed,
  7 skipped.
- T277 is closed. T278 was subsequently implemented, verified, and closed as
  recorded above; the T277 branch was not merged.

## Task Ordering
1. T277 — Generation information and explicit deletion (complete and verified).
2. T278 — Vector storage composition and integration verification (complete and
   verified).

Each task requires its own authorized session and must follow its approved
specification and acceptance criteria.

## Verified Findings
- T278 verification (2026-11-09; commit
  `e63952fad1ba2c12477e02cfa384512242b6320e`, prepared implementation
  `4bd41543dde2cc4c52299cfaa0d2b702082cae6b`, base
  `b08225e864ad386f0a558620e9343d318caec903`):
  `build_vector_store(settings)` constructs one `QdrantClientConfig` from the
  explicit Qdrant URL and optional API key and delegates to the approved
  `QdrantClientAdapter.from_config`. FastAPI lifespan exposes exactly one
  application-owned instance as `app.state.vector_store`; construction and
  startup perform no Qdrant network I/O because the adapter disables SDK
  compatibility checks. `/health` remains static and independent. One in-scope
  startup-test defect was fixed in `e63952f`: replacing the `socket.socket`
  class also blocked anyio's internal `socketpair()`; the guard now blocks only
  outbound `connect`/`connect_ex`/`create_connection`. The composed store
  completed the real Qdrant lifecycle (create → upsert → verify → activate →
  inspect → inactive delete) and cleaned up its alias and collections. Focused
  suite: 193 passed, 1 skipped; integration: 1 passed; full regression: 1008
  passed, 8 skipped; in-image `--network none` startup completed with a
  `QdrantClientAdapter` present, `/health` HTTP 200, and no Qdrant request.
  `git diff --check` clean.
- T277 verification (2026-11-09; commit
  `7c7f85550b7a5ec7dbb446c72a4d1c5e8217d7dc`, prepared implementation
  `0c0d7716b7b68a46687b7334b91e81519a23a2c0`, base
  `1a5f431860b11c5419a9a1bb9ced88ac57cecc9e`):
  `QdrantClientAdapter.get_generation_info` reads the derived collection,
  requires one unnamed dense vector configuration, returns the actual vector
  dimension and distance, uses an exact point count, and reports `is_active`
  only when the collection is the current `knowledge_vectors_active` target;
  missing collections raise `VECTOR_GENERATION_NOT_FOUND`. `delete_generation`
  derives the collection name, verifies existence, rejects the active alias
  target, re-reads alias state immediately before deletion, requires an explicit
  `True` confirmation, never mutates the alias or performs automatic cleanup,
  and returns the immutable confirmed result only after deletion; missing
  collections raise `VECTOR_GENERATION_NOT_FOUND` and active deletion raises
  `VECTOR_GENERATION_ACTIVE_DELETE_REJECTED`. One in-scope cause-chain defect
  was fixed in `7c7f855`; focused tests 190 passed, live Qdrant lifecycle
  integration passed, full regression 1005 passed with 7 skips, and the startup
  boundary remained free of Qdrant network I/O.
- T276 verification (2026-11-08; commit
  `b898f65a0e2e5ac538ddcf0bd9ee54c45f573004`, prepared implementation
  `b86e89542f73a6f6d9dd99c0ca98dfa308940296`, base
  `92444a9c3a05fec79b9603df53666afd102f042f`):
  `QdrantClientAdapter.verify_generation` reads the derived collection, requires
  one unnamed 768-dimensional Cosine vector configuration, compares the exact
  Qdrant count with the expected point count, returns the immutable
  `GenerationVerificationResult` only when all checks pass, and normalizes every
  failure to `VECTOR_GENERATION_BUILD_FAILED` with the normalized cause chain.
  `QdrantClientAdapter.activate_generation` refuses activation without a prior
  successful verification in the same adapter, re-verifies immediately before
  switching, validates the current active alias target, and performs one atomic
  `update_collection_aliases` call (create-only for first activation,
  delete-plus-create for replacement), requiring an explicit `True`
  confirmation. Lost responses are reconciled against alias state; the previous
  generation is retained; failure leaves the alias unchanged; and all failures
  normalize to `VECTOR_GENERATION_ACTIVATION_FAILED`. One test-double defect was
  found and fixed (unset alias attributes read directly); production code was
  unchanged. Focused offline suite: 178 passed. Live integration against Qdrant
  v1.20.0 passed first activation, replacement activation, retention,
  idempotent already-active activation, wrong-count and missing-collection
  rejection, unverified-activation rejection, post-verification invalidation,
  and zero-point verification. Full regression: 993 passed, 7 skipped. Startup
  with networking disabled and socket/`QdrantClient` stubs completed with
  `/health` HTTP 200 and no `vector_store`; `git diff --check` clean.
- T274 verification (2026-11-06; commit
  `615caa8a2833f8dd34fe86cc51c989117cf0c9db`):
  `docker/qdrant/Dockerfile` extends `qdrant/qdrant:v1.20.0` and installs only
  `curl`; `docker-compose.yml` builds
  `ai-customer-support-qdrant:v1.20.0`, uses
  `curl -fsS http://localhost:6333/readyz` with the approved timing, and
  requires `condition: service_healthy`; `.env.example` documents
  `QDRANT_URL` and the optional `QDRANT_API_KEY`;
  `src/app/core/config.py` defines `qdrant_api_key` as absent-or-non-empty; and
  focused configuration tests cover the URL, optional key, rejected empty key,
  and example documentation. `docker compose config` and the Qdrant image build
  exited 0; the Compose Qdrant healthcheck reached `healthy` in 5.73 seconds
  with output `all shards are ready`. Focused configuration tests: 6 passed;
  full regression: 970 passed, 7 skipped. With networking disabled and socket
  and `QdrantClient` construction stubbed to fail, startup completed, `/health`
  returned HTTP 200, and no Qdrant network I/O occurred. `docker compose up -d
  api` started the API only after Postgres and Qdrant were healthy, and
  `GET /health` returned HTTP 200. `git diff --check` was clean.
- T273 implementation (2026-11-06; commit
  `fdff9c5afa71dfd96befad72359bc0e35930a036`):
  `src/app/rag/vector_storage/qdrant_adapter.py` implements the Qdrant SDK
  boundary behind the application-owned `VectorStore` protocol. The adapter
  builds the client from explicit configuration, applies the 10-second
  per-attempt timeout, and normalizes SDK exceptions, wrapped HTTPX causes,
  rate-limit responses, parsing failures, and unknown failures into the
  application-owned taxonomy without exposing SDK types or raw response bodies.
  `src/app/rag/vector_storage/retry.py` implements a vector-storage-local
  retry policy, independent of LLM retry: maximum 3 total attempts, 0.5-second
  base delay, 8-second maximum delay, Full Jitter
  (`random.uniform(0, min(0.5 * 2**n, 8))`), and a separate 10-second
  per-attempt timeout. Sleep and random sources are injectable for deterministic
  tests. Focused vector-storage suite: 149 passed; full regression: 964 passed,
  7 skipped. Commit is pushed to `master`. No lifecycle orchestration,
  startup network I/O, container configuration, or generation persistence was
  introduced.
- T272 implementation (2026-11-03):
  `src/app/rag/vector_storage/contracts.py` defines the frozen application DTOs
  `CreateGenerationRequest`, `CollectionInfo`, `UpsertPointInput`,
  `UpsertPointsRequest`, `UpsertPointsResult`, `VerifyGenerationRequest`,
  `GenerationVerificationResult`, `ActivateGenerationRequest`,
  `GenerationActivationResult`, `GetGenerationInfoRequest`, `GenerationInfo`,
  `DeleteGenerationRequest`, and `GenerationDeletionResult`, plus the
  `VectorStore` protocol. Validation enforces 64-character lowercase hex
  generation/embedding-config IDs, 768-dimensional finite non-boolean vectors,
  batches of 1–64 unique chunk IDs and derived point IDs, the exact eleven
  non-generation payload fields with matching `chunk_id`, derived
  `knowledge_vectors_g_<generation_id>` collection names, fixed `Cosine`
  distance for collection and verification results, and success-only result
  objects. `search` is present only as a reserved protocol operation.
  `src/app/rag/vector_storage/identity.py` defines the fixed project namespace
  `452d7fec-5a06-47c6-801d-eb0363eec5c4`, canonical sorted-compact UTF-8 JSON
  SHA-256, and `UUIDv5(PROJECT_VECTOR_NAMESPACE, chunk_id)` point identity.
  `src/app/rag/vector_storage/exceptions.py` defines all nine stable §9 error
  codes with retryability metadata; build and activation failures preserve the
  underlying cause and retry eligibility. Focused offline suite: 63 passed;
  full regression: 878 passed / 7 skipped; static import scan found no Qdrant,
  HTTPX, SQLAlchemy, psycopg, FastAPI, settings, persistence, or retrieval
  imports; `git diff --check` clean.
- T271 implementation (2026-10-25):
  `src/app/rag/embeddings/composition.py` defines
  `build_embedding_service(settings)`, which constructs one
  `OllamaEmbeddingProvider(base_url=settings.ollama_url)` (approved D-6) and
  injects it into `EmbeddingService.from_settings(settings, provider)`.
  `src/app/main.py` calls the factory in the startup lifespan and exposes the
  result through `app.state.embedding_service`; the service is constructed once
  per process. `tests/rag/embeddings/test_composition.py` covers the factory
  identity and settings mapping, the explicit base URL, startup exposure and
  instance reuse, `/health`, and the absence of a new endpoint, consumer, or DI
  framework. Focused offline embeddings suite: 303 passed / 3 skipped; full
  regression: 815 passed / 7 skipped; in-image startup with `--network none`
  constructed `EmbeddingService` (`ollama:nomic-embed-text:v1.5`, dimension
  768) and served `/health` with HTTP 200; `git diff --cached --check` clean.
- T270 live conformance (2026-10-25):
  `tests/rag/embeddings/test_ollama_conformance.py` adds three opt-in live
  tests gated by `RUN_LIVE_OLLAMA=1`; the default and offline focused suites
  skip them. The metadata test records the `GET /api/tags` entry for
  `nomic-embed-text:v1.5`; the raw response test records the `POST /api/embed`
  response model and measured dimension; the adapter test exercises
  `OllamaEmbeddingProvider` against the live model. Observed evidence: model
  name `nomic-embed-text:v1.5`; digest
  `0a109f422b47e3a30ba2b10eca18548e944e8a23073ee3f3e947efcf3c45e59f`
  (verbatim, evidence only, not runtime verification); response model equal to
  the pinned tag; dimension `768` (three vectors, 2,304 values) with all values
  finite; reported details include `family=nomic-bert`, `parameter_size=137M`,
  `quantization_level=F16`, `context_length=2048`, and
  `embedding_length=768`. The observed dimension equals
  `PROVISIONAL_EMBEDDING_DIMENSION`; the value is confirmed by live measurement
  and no specification amendment is required. Live conformance: 3 passed;
  focused offline embeddings suite: 300 passed / 3 skipped; full regression:
  812 passed / 7 skipped; `git diff --cached --check` clean.
- T269 implementation (2026-10-25):
  `src/app/rag/embeddings/service.py` defines
  `EmbeddingService(provider, config=None, batch_size=16, timeout=30.0,
  retry_policy=None, sleep=None)`. Construction builds one effective
  `EmbeddingConfig`, validates `provider.identity` against
  `f"{config.provider}:{config.model}"` (`EmbeddingConfigurationError` on
  mismatch or non-string identity), rejects non-positive `batch_size` and
  `timeout`, and accepts only `EmbeddingRetryPolicy`.
  `embed_chunks` returns an empty `EmbeddingResult` with `retry_count == 0` for
  empty input without calling the provider, rejects duplicate `chunk_id` values
  with `ValueError("duplicate chunk_id")` before any call, prepends
  `search_document: ` exactly, splits consecutive batches of at most
  `batch_size`, preserves input order across batches, copies all chunk
  provenance, and aborts the whole run on any failed batch. Service validation
  raises `EmbeddingResponseError` with `empty_embeddings`, `count_mismatch`,
  `dimension_mismatch`, or `non_finite_value`; provider response reasons are
  preserved through normalization; invalid vector element types are rejected as
  `malformed_response` without leaking a raw `TypeError`. Provider errors
  normalize by explicit type, already-normalized `EmbeddingError` values pass
  through, unexpected exceptions become `EmbeddingUnexpectedError` with
  `__cause__`, and `CancelledError` is not swallowed. Retries are per batch,
  bounded to `1 + max_retries`, use bounded exponential backoff with injectable
  sleep, pass the configured timeout to every attempt, and do not introduce an
  overall deadline. Aggregate `retry_count` includes retries from earlier
  successful batches, excludes the terminal attempt, and is attached to
  successful results and terminal application errors, including validation
  failures after earlier retries. `src/app/rag/embeddings/retry.py` defines the
  approved embeddings-local `EmbeddingRetryPolicy` with defaults
  `2 / 0.5 / 8.0 / 0.0`, mirrored validation and delay semantics, and
  `from_settings` over `embedding_*` values; neither module imports `app.llm`.
  Additive settings are `embedding_batch_size` (16, `gt=0`),
  `embedding_timeout_seconds` (30.0, `gt=0`), `embedding_max_retries`
  (2, `ge=0`), `embedding_retry_base_delay` (0.5, `ge=0`),
  `embedding_retry_max_delay` (8.0, `ge=0`), and `embedding_retry_jitter`
  (0.0, `ge=0`), with `max_delay >= base_delay` enforced at construction;
  `.env.example` documents all six. Focused offline embeddings suite: 300
  passed; adjacent RAG suite: 670 passed / 4 skipped; full regression: 812
  passed / 4 skipped; static import scan and no-write test clean; `git diff
  --check` clean.
- T268 implementation (2026-10-25):
  `src/app/rag/embeddings/providers/ollama.py` defines
  `OllamaEmbeddingProvider(base_url, transport=None)`. The base URL is explicit
  and no environment variable is read (approved D-6). The adapter reports the
  pinned identity `ollama:nomic-embed-text:v1.5`, posts exactly
  `{"model": "nomic-embed-text:v1.5", "input": [...]}` to
  `POST {base_url}/api/embed`, preserves input order without adding or removing
  prefixes, and applies the per-attempt `timeout` to every HTTP timeout
  component. It requires the response `model` to be a string equal to the
  pinned tag; treats a missing `embeddings` key as reason `missing_embeddings`,
  a non-array envelope or invalid vector element as `malformed_response`, and
  invalid JSON as `invalid_json`; accepts an empty `embeddings` array as
  structurally valid; and returns tuple-of-tuple vectors of floats. Count,
  dimension, and finiteness are deliberately not validated by the adapter
  (service invariants). HTTP status mapping is Ollama-local: 429 rate limit;
  401/403 authentication; 400/422 invalid request; 404 model not found; 5xx
  unavailable; other statuses generic. Connection, timeout, and other transport
  failures normalize to provider types, and no raw `httpx` exception escapes.
  No model metadata endpoint is called, no digest field exists, and no digest
  verification is claimed. Focused offline embeddings suite with
  `--network none`: 221 passed; adjacent RAG suite: 591 passed / 4 skipped;
  full regression: 733 passed / 4 skipped; static import scan found no
  `app.llm`, Qdrant, SQLAlchemy, psycopg, FastAPI, persistence, or metadata
  import; `git diff --check` clean.
- T267 implementation (2026-10-25): `src/app/rag/embeddings/contracts.py`
  provides frozen `EmbeddingConfig`, `ChunkEmbedding`, and `EmbeddingResult`
  with validation on direct construction; pinned constants are provider
  `ollama`, model `nomic-embed-text:v1.5`, provisional dimension `768`,
  document prefix `search_document: `, query prefix `search_query: `,
  normalization `none`, and algorithm version `embeddings-v1`.
  `EmbeddingConfig.config_id` is the lowercase SHA-256 of the exact canonical
  JSON payload in §5.4 and excludes the served digest and all operational
  settings. `ChunkEmbedding` stores provenance and an immutable float vector
  without chunk text; `EmbeddingResult` preserves input order, validates unique
  chunk IDs, matching configuration IDs, vector length, and finite values, and
  exposes a read-only `by_chunk_id` mapping. The provider and application error
  taxonomies expose every approved type; `normalize_provider_error` maps by
  explicit provider type, preserves response reason codes and `__cause__`, and
  keeps messages free of chunk text and vectors. Focused offline embeddings
  suite: 175 passed; adjacent RAG suite: 370 passed / 4 skipped; full
  regression: 687 passed / 4 skipped; Alembic upgrade head exit 0;
  `git diff --check` clean.
- RetryPolicy defaults: max_retries=2, base_delay=0.5, max_delay=8.0,
  jitter=0.0. Construction validates invariants and raises ValueError on
  invalid values (negative limits, max_delay < base_delay, jitter < 0).
- Retries apply only to normalized provider errors with `retryable=True`;
  total provider attempts are bounded to `1 + max_retries`.
- Backoff is bounded exponential: `min(base_delay * 2**attempt, max_delay)`,
  with optional jitter. Sleep is injectable, so unit tests never wait.
  Backoff is separate from, and never consumes, the per-attempt timeout;
  no overall deadline is introduced.
- Non-retryable provider errors, unexpected/programming errors, and
  already-normalized `LLMError` pass-through paths are not retried.
  Cancellation/`BaseException` is never swallowed; `__cause__` is preserved.
- Retry count is observable: `response.metadata["retry_count"]` on success;
  `error.retry_count` on exhausted failure. Retry loop state is local per
  call, so concurrent requests do not share mutable retry state.
- LLMService does not eagerly call `get_settings()`; the policy is injected.
  `RetryPolicy.from_settings(settings)` is available for the composition root.
- Token/cost tracking (T254): `LLMCost` carries Decimal input/output/total costs
  plus currency; exposed via additive `LLMResponse.cost`. Cost is computed only
  for the returned successful response and never affects retry decisions.
- Pricing is externalized (`LLM_PRICING` JSON per 1M tokens, single currency);
  absent/empty pricing is valid and means cost unavailable; malformed JSON and
  negative prices fail clearly. Configured zero is a known zero, never missing.
- `cost_status` is deterministic: pricing_missing -> usage_unavailable ->
  partial -> complete. Costs quantize to 12 decimals, ROUND_HALF_UP, under a
  local decimal context.
- Ollama preserves provider-reported totals; otherwise derives `total_tokens`
  only when both input and output counts are known. Unknown stays None.
- T258 root resolution: `default_repo_root()` is
  `Path(app.__file__).resolve().parents[2]`; absolute configured roots are
  returned unchanged, relative roots resolve against an injectable repo root,
  and resolution is working-directory independent.
- T258 configuration: `knowledge_dir` defaults to `knowledge`,
  `knowledge_max_document_bytes` to 1 MiB, and
  `knowledge_max_documents_per_run` to 1000; both limits are `gt=0` and the
  service constructor rejects non-positive values before discovery.
- T259 verification: ingestion acceptance criteria met and closed; focused
  ingestion suite 100 passed / 4 skipped, including an offline rerun with
  `--network none`; full regression 242 passed / 4 skipped; Docker
  `default_repo_root()` prints `/app`; ingestion code imports no network client
  and performs no writes.
- T261 verification: `chunk_document` follows §6 with a deterministic fixture
  tokenizer. Empty and whitespace-only content short-circuits to zero tokens
  and zero chunks without calling the tokenizer; non-empty content tokenizes
  exactly once and validates/normalizes spans per §5. Boundaries prefer the
  rightmost paragraph, then sentence, then word boundary, with a hard cut;
  chunks are exact source slices with code-point offsets and contiguous token
  indexes; every chunk satisfies `token_count <= max_tokens`; overlap never
  exceeds its target and the next window always advances. Focused chunking
  suite: 199 passed; full regression: 441 passed, 4 skipped.
- T264 verification (2026-10-24): the scope audit found only the approved T263
  adapter, its tests, and the `tokenizers==0.23.3` pin; no LLM, domain,
  infrastructure, or ingestion changes since T259, and the only configuration
  change is the approved additive T262 chunking settings. The vendored asset is
  711,396 bytes with the approved SHA-256. Focused chunking suite with
  `--network none`: 265 passed (exit 0); adapter conformance offline: 30 passed
  (exit 0); full regression with PostgreSQL healthy and migrations at head:
  507 passed, 4 skipped (exit 0); the measured identity equals the approved
  identity; `git diff --check` was clean (exit 0). No defect was found, no
  implementation code changed, and T264 closed verification-only.
- T265 verification (2026-10-24): `Dockerfile` now copies the pinned asset to
  `/app/assets/tokenizers/nomic-embed-text-v1.5/tokenizer.json` and
  `.env.example` for the in-image test fixture. The image
  `ai-customer-support-t265:local` built successfully (exit 0). With no bind
  mount and `--network none`, the packaged asset hash is
  `d241a60d…e5c66`, `default_repo_root()` is `/app`, the adapter reports the
  approved identity, the fixed sample tokenizes into 11 partitioning spans, and
  the focused chunking suite passes (265 passed, exit 0). The full regression
  suite from the image passes with networking for PostgreSQL and live Ollama
  (507 passed, 4 skipped, exit 0). `git diff --check` was clean (exit 0). No
  adapter, application, test, or migration code changed.
- T266 verification (2026-10-24): `src/app/rag/chunking/composition.py` builds
  one `NomicEmbedTextTokenizer` from the pinned asset and injects it into
  `ChunkingService.from_settings`; the `src/app/main.py` lifespan exposes the
  service through `app.state.chunking_service`. Imports across `src/`, `tests/`,
  and `migrations/` now use the canonical `app` root, and the `Dockerfile` CMD is
  `uvicorn app.main:app`. The new integration suite covers the approved identity,
  settings-derived maximum and overlap, end-to-end `KnowledgeDocument` chunking
  with exact source slices and recomputed chunk IDs, network-free factory use,
  startup exposure with one instance per process, and a source scan rejecting
  `src.app.*` imports. The image `ai-customer-support-t266:local`
  (`sha256:45b21c159abee3122fb91a393dc58ae2f0ca7275b3ca313ab3d4393d0b494a26`)
  contains the approved asset hash and identity. Without a repository bind
  mount: focused offline suite 270 passed (exit 0); full regression 512 passed,
  4 skipped (exit 0); `uvicorn app.main:app` served `/health` with HTTP 200 and
  shut down cleanly under `--network none`; `alembic upgrade head` exited 0; and
  `git diff --check` was clean (exit 0).
- Latest full test run: 993 passed, 7 skipped (2026-11-08, `pytest tests` from
  `ai-customer-support-t276:local` with PostgreSQL and Qdrant running and network
  access for the live Ollama integration test; the skips are the 4 unchanged
  environment-conditional ingestion permission fixtures plus the 3 opt-in live
  embedding conformance tests).
- T262 verification: additive settings default to 500/75, are environment
  configurable, and reject `overlap_tokens >= max_tokens` at `Settings`
  construction. `ChunkingService` builds one config per service, uses
  `from_settings` without importing or calling `get_settings`, rejects duplicate
  `(source_path, document_id)` pairs before tokenizing, preserves zero-chunk
  documents, and aggregates through `ChunkingResult` so ordering is independent
  of input order. Focused chunking suite: 235 passed; full regression: 477
  passed, 4 skipped. No changes outside T262 file scope.
- Embedding/tokenizer decision approval (2026-10-23):
  `specs/rag/embedding-tokenizer-decision.md` records Ollama
  `nomic-embed-text:v1.5`, `tokenizers==0.23.3`, repository
  `nomic-ai/nomic-embed-text-v1.5` at revision
  `e9b6763023c676ca8431644204f50c2b100d9aab`, asset `tokenizer.json`, and the
  identity format
  `tokenizers:<lib_version>:<model_id>@<revision_sha>:<sha256(tokenizer.json)>`.
  `model_id` is the tokenizer/model repository, not the Ollama serving tag; the
  serving tag is excluded from the chunking identity so serving-side changes do
  not force re-chunking. The adapter loads the pinned asset from a local
  filesystem path and tokenizes without runtime network access or Hugging Face
  Hub access; dependency installation is normal development setup, with no
  offline-installation requirement. Adapter behavior disables special tokens,
  truncation, and padding. The conservative input limit is 2048 tokens. The
  asset checksum, dependency installability, local runtime behavior, and the
  `500 + prefix + special <= 2048` check are T263 verification items and were
  not performed by this documentation-only approval. They were subsequently
  verified in T263; see the T263 implementation finding below.
- T263 implementation (review documentation corrections applied):
  `src/app/rag/chunking/tokenizer_adapter.py` loads the vendored asset from
  disk, computes the full SHA-256 from the same bytes it parses, and verifies
  code-point offsets before using the existing `normalize_spans` helpers. It
  does not mutate the loaded configuration: truncation and padding must already
  be disabled, otherwise it raises `asset_truncation_enabled` or
  `asset_padding_enabled`; special-token insertion is disabled per call.
  Identity is
  `tokenizers:0.23.3:nomic-ai/nomic-embed-text-v1.5@e9b6763023c676ca8431644204f50c2b100d9aab:d241a60d5e8f04cc1b2b3e9ef7a4921b27bf526d9f6050ab90f9267a1f9e5c66`,
  computed from the vendored file; no digest is hard-coded. Compatibility
  measured at `500 + 4 prefix + 2 special = 506 <= 2048`. Focused adapter
  tests: 30 passed (including four configuration-mutation tests); chunking
  suite: 265 passed; full suite: 507 passed, 4 skipped; adapter suite with
  `--network none`: 30 passed. Committed at
  `0e5af08dc6c8ec3375a0361836e9d7e0c7196c31`; the working tree was clean after
  the commit. T264 subsequently verified and closed the task.
- Day 26 chunking approval (2bab0a1):
  `specs/rag/knowledge-document-chunking.md` is Status: Approved. It defines
  token-based chunking with a 500-token maximum and 75-token overlap that were
  provisional at approval; deterministic configuration and chunk IDs with
  `source_path` included in chunk identity; exact Unicode code-point source
  slices; a precise raw-token-span validation and whitespace-normalization
  contract; zero-chunk representation for empty and whitespace-only documents;
  duplicate `(source_path, document_id)` rejection; and an original five-task
  breakdown T260–T264, to which T265 and T266 were added later.
  T260–T262 have since completed; T263 has since completed and is committed at
  `0e5af08dc6c8ec3375a0361836e9d7e0c7196c31`; T264 subsequently closed
  verification-only, and T265 packaged the asset in the image. The embedding
  model/tokenizer decision was subsequently approved (see above). No
  implementation code or dependencies were added by the approval.
- Prompt Management approval (8bc03aa): implementation
  `src/app/llm/prompt_management.py` uses stdlib `string.Template` with
  strict `substitute`; validates string names/values, then missing, then
  unexpected before rendering, so no partial output. Values are single-pass
  substituted (never re-evaluated as templates). Template/variable mismatch,
  bad syntax, missing files, and render failures all map to
  `InvalidPromptTemplateError`; unknown/missing/unexpected/invalid-value each
  have a distinct testable type. Error messages carry identifiers/names only,
  never variable values or secrets. No network, no code eval, template file
  never modified. Single shipped template
  `src/app/llm/prompts/support_message_analysis.txt` (`$customer_message`
  only) matches its `PROMPT_DEFINITIONS` entry and contains no secrets.
- Path-traversal hardening is consistent, not a scope expansion: absolute
  paths, `..` segments, and resolved-path escape all raise the existing
  `InvalidPromptTemplateError` (see spec decision log). Covered by
  `test_path_traversal_is_rejected`; no new contract introduced.

## Open Questions
- Phase 4 RAG: ingestion (T255–T259), chunking (T260–T266), and the embeddings
  sequence (T267–T271) are complete. The asset is vendored, the dependency pin
  is present, and input-length compatibility is recorded as `506 <= 2048`. T264
  closed verification-only, T265 packaged and verified the asset in the image,
  T266 production-wired the chunking composition root, T270 completed live
  Ollama conformance, and T271 production-wired the embedding composition root.
  The Vector Storage specification and task breakdown are approved. T272–T278
  are complete and closed.
- Embeddings specification: `specs/rag/knowledge-document-embeddings.md` is
  approved at Revision 2 (2026-10-24) and its implementation sequence T267–T271
  is complete. Decisions D-1 through D-6 are resolved as recorded in the
  specification's §2.3 and §2.4. T270 observed dimension `768`, which equals
  the provisional expected value and is now confirmed by live measurement; the
  served model digest is recorded only as T270 evidence and is not verified at
  runtime in V1; and D-6 preserves the existing `OLLAMA_URL`/`OLLAMA_BASE_URL`
  inconsistency without changing LLM behavior.
- Embeddings retry-count contract (specification §8.7, approved): successful
  calls report total additional attempts; failures report retries performed
  before the terminal failure, including earlier successful batches. This
  extension of the LLM convention was approved with Revision 2.
- Chunking defaults of 500 tokens and 75 tokens of overlap are confirmed for
  the approved model: `500 + 4 prefix + 2 special = 506 <= 2048`.
- T265 — Docker tokenizer asset packaging — is complete and committed at
  d126cb7. The image contains the pinned asset at the adapter path, and asset
  hash, identity, fixed sample, focused offline suite, and full regression were
  verified without a repository bind mount.
- T266 — Chunking composition-root wiring — is complete and committed at
  35e869b. The canonical `app` import root is used throughout, `uvicorn
  app.main:app` is the runtime entry point, and the composed service is exposed
  through `app.state`.
- Vector Storage specification and task breakdown are approved. T272–T278 are
  complete and closed. A draft Retrieval specification is available at
  `specs/rag/knowledge-retrieval.md` on `docs/rag-retrieval-sdd-draft`; it is not
  approved and authorizes no implementation. Decision R-1 (query embedding
  ownership) was approved on 2026-11-09: extend the existing `EmbeddingService`
  with typed `embed_query(query)` alongside `embed_chunks()`, keeping provider,
  model, prefixes, validation, timeout, and retry inside the Embeddings boundary.
  Query/document vectors must share an explicitly compatible embedding-space
  identity; equal dimensions alone are insufficient. R-2 (V1 retrieval mode) was
  approved on 2026-11-09: dense semantic search only using the existing dense
  768-dimensional Cosine vector through `knowledge_vectors_active`; sparse and
  hybrid search are excluded from V1 and require a separate Vector Storage
  specification amendment, generation rebuild plan, and comparative evaluation
  before any future adoption. The required Embeddings specification amendment
  must be included in the Retrieval task breakdown before implementation.
  R-3 (result limits) was approved on 2026-11-09: `limit` defaults to 5, accepts
  values from 1 through 20, rejects out-of-range values before Qdrant, and does
  not support pagination in V1. R-4 (score threshold) was approved on 2026-11-09: omit `score_threshold` from
  the V1 request contract; apply no default or caller-supplied threshold. Return
  the top bounded candidates by similarity and reconsider thresholding only
  after retrieval evaluation. R-5 (metadata filters) was approved on 2026-11-09: exact-match allowlist for
  `document_id`, `source_path`, `format`, `chunking_config_id`, and
  `embedding_config_id`; AND across fields and OR within values. Unknown fields,
  unsupported operators, and empty values are rejected before Qdrant; filters
  are applied server-side. R-6 (`chunk_index` filtering) was approved on 2026-11-09: exclude exact and
  range filters on `chunk_index` from V1 while retaining the field in returned
  provenance. R-7 (reranking) was approved on 2026-11-10: exclude model-based reranking from
  V1. Establish and evaluate the dense baseline first; any future reranker needs
  a separate specification supported by measurable quality, latency, and cost
  evidence. R-8 (missing active alias) was approved on 2026-11-10: raise normalized
  `ActiveGenerationNotFound`, distinct from an empty successful result. R-9
  (equal-score ordering) was approved: preserve Qdrant order without a secondary
  sort or cross-call stability guarantee. R-10 (query validation) was approved:
  reject empty-after-trim input, embed the original unmodified query, and enforce
  the original string's Unicode code-point length using configurable
  `retrieval_max_query_length` (default 2000, integer greater than zero). R-11
  (result payload) was approved: return exact stored chunk content and all stored
  provenance fields with the score. R-12 (composition) was approved: reuse the
  application-owned EmbeddingService and VectorStore through the composition
  root; no startup network I/O, with embedding/search only on retrieval
  invocation. R-13 (filter cardinality) was approved on 2026-11-10: a retrieval request may contain at most 5 distinct allowlisted filter fields and at most 20 values per field; cardinality violations are rejected before Qdrant. All Retrieval decisions R-1 through R-13 are now approved; the
  Retrieval specification remains a draft pending final consistency review and
  dependency-ordered task breakdown. No implementation is authorized. Context
  construction, source attribution, evaluation, and RAG failure handling remain
  separate SDD cycles.
- Retry concrete defaults (chosen in T253) may be revisited during future
  hardening; not a Phase 3 blocker.

## Retrieval SDD — Decision Status (2026-11-10)

- Retrieval decisions R-1 through R-13 and R-15 are approved; Retrieval SDD
  remains a draft pending consistency review and dependency-ordered task
  breakdown.
- R-15 result contract: the retrieval response envelope carries
  `active_generation_id`; each candidate retains `generation_id`. The
  candidate identity must equal the envelope identity, including the empty
  result case where the envelope still identifies the verified active
  generation. A mismatch fails the complete operation with no partial result.
  The envelope identity must come from trusted generation-level metadata
  established by the required Vector Storage Amendment.
- R-14 sequencing is approved: complete Retrieval SDD and its task breakdown
  first; then prepare and approve a separate Vector Storage specification
  amendment and its implementation/verification tasks. No Retrieval
  implementation may begin until that amendment is implemented, verified, and
  closed.
- R-14 approves sequencing only. The technical amendment contract remains
  unapproved. The proposed direction is to store trusted `embedding_config_id`
  at generation/collection metadata level, expose it through `GenerationInfo`,
  and validate it during generation verification. Retrieval must compare the
  query embedding identity against the active generation identity before
  Qdrant search, including for empty generations, and fail closed when identity
  is missing or incompatible. The exact metadata, migration/backfill/rebuild,
  and recovery contract must be specified and approved separately.
- No Retrieval implementation is authorized.

## Rules
- Specifications are the source of truth.
- Never start RAG before Phase 3 closure.
- Implement only one task per session.
- Do not repeat completed audits unless evidence is stale
  or a specific change requires re-verification.
- Update this file at every verified task closure.


## Retrieval SDD — Decision Update (2026-11-13)

- R-16 Error Taxonomy is approved: Retrieval owns the stable error contract exposed at its boundary. It explicitly maps normalized Embeddings and Vector Storage failures into Retrieval-owned typed errors while preserving the original normalized exception as `__cause__`. The agreed categories are `InvalidRetrievalRequest`, `ActiveGenerationNotFound`, `IncompatibleEmbeddingSpace`, `RetrievalEmbeddingError`, `RetrievalVectorSearchError`, and `RetrievalResponseContractError`.
- Retrieval does not import or expose raw Qdrant SDK, HTTPX, or provider-specific exceptions. EmbeddingService and Vector Storage retain sole ownership of their respective retry loops; Retrieval adds no retry loop. Cancellation propagates unchanged, empty results remain successful, and malformed or generation-inconsistent candidates fail the complete operation without partial results.
- R-1 through R-13 and R-15 through R-16 are approved; R-14 is approved for sequencing only. Retrieval SDD remains a draft pending remaining decisions, consistency review, and a dependency-ordered task breakdown. No Retrieval implementation is authorized.


## Retrieval SDD — Decision Update (2026-11-13)

- R-17 Observability is approved (option A): emit a structured metadata-only event for each completed Retrieval operation. Fields include caller-provided correlation ID when available, active generation ID, embedding config ID, requested limit, result count, filter field names only, embedding/search/total durations, upstream retry count, outcome, and stable Retrieval error code on failure.
- Privacy constraints: never log query text, chunk content, vectors, filter values, credentials, raw provider/storage response bodies, or exception text. Successful empty results remain distinguishable from failures. Retrieval does not invent a cross-system correlation ID and telemetry does not alter the Retrieval result/error contract.
- R-1 through R-13 and R-15 through R-17 are approved; R-14 is approved for sequencing only. Retrieval SDD remains a draft pending remaining decisions, consistency review, and a dependency-ordered task breakdown. No Retrieval implementation is authorized.


## Retrieval SDD — Decision Update (2026-11-13)

- R-18 Failure Atomicity is approved (option A — All-or-Nothing): a Retrieval invocation returns either a complete contract-valid result or a failure. It never returns partial candidates when query embedding, generation compatibility, vector search, payload validation, or envelope validation fails. A valid empty result remains a successful complete result.
- R-1 through R-13 and R-15 through R-18 are approved; R-14 is approved for sequencing only. Retrieval SDD remains a draft pending remaining decisions, final consistency review, and a dependency-ordered task breakdown. No Retrieval implementation is authorized.


## Retrieval SDD — Decision Update (2026-11-13)

- R-19 Timeout Policy is approved (option A): one Retrieval invocation has a 10-second overall deadline measured with a monotonic clock; query embedding has a maximum 5-second stage timeout; vector search has a maximum 3-second stage timeout. Each stage is capped by the remaining overall budget.
- Upstream retries consume the same stage and overall budget and may not reset or extend it. Retrieval adds no retry loop. No new stage starts after the overall deadline expires. Overall expiry raises Retrieval-owned `RetrievalDeadlineExceeded`; an upstream stage timeout is mapped under R-16 with its normalized cause preserved. Cancellation remains distinct and propagates unchanged; no partial result is returned.
- R-1 through R-13 and R-15 through R-19 are approved; R-14 is approved for sequencing only. Retrieval SDD remains a draft pending remaining decisions, final consistency review, and a dependency-ordered task breakdown. No Retrieval implementation is authorized.


## Retrieval SDD — Decision Update (2026-11-13)

- R-20 Concurrency Control is approved (option A): Retrieval uses bounded in-process concurrency and a finite waiting queue. Queue waiting consumes the R-19 overall deadline. A full queue rejects new arrivals immediately with `RetrievalCapacityExceeded`; an accepted queued request whose deadline expires receives `RetrievalDeadlineExceeded`. Cancellation while queued removes the waiter without starting work.
- Numeric concurrency and queue capacities are intentionally deferred to evidence-based task breakdown. They must account for actual worker/process/replica multiplication and upstream Embeddings/Qdrant capacity. The process-local limit must not be represented as a deployment-wide global limit.
- R-1 through R-13 and R-15 through R-20 are approved; R-14 is approved for sequencing only. Retrieval SDD remains a draft pending remaining decisions, final consistency review, and a dependency-ordered task breakdown. No Retrieval implementation is authorized.


## Retrieval SDD — Decision Update (2026-11-13)

- R-21 Caching is approved (option A): no Retrieval query-result cache in V1. Each accepted invocation follows the approved query-embedding and active-generation vector-search flow. Caching may be reconsidered only after baseline evaluation demonstrates a measurable need and a separate design addresses generation/config/filter-aware cache identity, invalidation, freshness, and bounded resource behavior.
- R-1 through R-13 and R-15 through R-21 are approved; R-14 is approved for sequencing only. Retrieval SDD remains a draft pending remaining decisions, final consistency review, and a dependency-ordered task breakdown. No Retrieval implementation is authorized.


## Retrieval SDD and Task Breakdown Approval — 2026-11-14

- Specification: `specs/rag/knowledge-retrieval.md`.
- Task breakdown: `specs/rag/knowledge-retrieval-tasks.md`.
- Decisions R-1–R-13 and R-15–R-21 are approved. R-14 is sequencing approval only; no technical Vector Storage amendment details are approved.
- Retrieval V1 is dense semantic search through `knowledge_vectors_active`, default limit 5/max 20, exact-match allowlisted metadata filters, no score threshold, no reranking, no hybrid search, and no result cache.
- Retrieval returns exact stored content/provenance and a trusted active-generation envelope; all operations are all-or-nothing.
- Retrieval-owned errors include `RetrievalDeadlineExceeded` and `RetrievalCapacityExceeded`.
- Required upstream gates: T279 Embeddings query-operation amendment (specification only), T280 its implementation/verification, then T281 separate Vector Storage generation-identity amendment (specification only) followed by its own approved implementation/verification tasks.
- Retrieval implementation is blocked until both upstream amendments are implemented, verified, and closed.
- T282–T288 are planned in the approved task breakdown. T282 is documentation-only capacity/topology sizing; numeric per-process concurrency and queue limits must be evidence-based and explicitly approved before runtime implementation.
- **Current authorized implementation task:** None. T279 is the next planned task and requires separate explicit authorization.
- Approval authorizes planning only. No Retrieval or upstream implementation has been started or authorized by this approval.


## T279 — Embeddings Query Operation Amendment (2026-11-14)

- Draft amendment EMB-Q-001 appended to `specs/rag/knowledge-document-embeddings.md`.
- Draft task breakdown added at `specs/rag/knowledge-document-embeddings-query-tasks.md`.
- Proposed API: `EmbeddingService.embed_query(query: str) -> QueryEmbedding`.
- The query operation reuses the existing provider, `EmbeddingConfig`, shared `embedding_config_id`, query prefix, timeout, retry policy, and normalized error taxonomy. Document embeddings remain unchanged.
- T279 is documentation-only. No production code or tests were changed.
- **Status:** Approved by user on 2026-11-14.
- **T280:** Query-operation implementation explicitly authorized by user on 2026-11-14.
- **Current authorized implementation task:** T280 — Query operation implementation only.
- Retrieval remains blocked pending T280 implementation/verification/closure, and the separate T281 Vector Storage generation-identity amendment and its implementation/verification.


## T279 Approval and T280 Authorization — 2026-11-14

- User approved Amendment EMB-Q-001 and its T280 task breakdown.
- User explicitly authorized T280 — Query operation implementation.
- T280 is the only currently authorized implementation task. Implement only the approved query operation, contract, and tests within its file scope; do not begin T281 or Retrieval.
- T279 remains documentation-only and contains no production code changes.


## T280 — Query Embedding Implementation (2026-11-14)

- T280 implementation is in progress on branch `feature/t280-embeddings-query-operation`.
- Added frozen `QueryEmbedding` result contract with validated immutable vector and shared `embedding_config_id`.
- Added `EmbeddingService.embed_query(query)` using the existing provider, query prefix, configured timeout, retry policy, and error normalization.
- Added offline contract and service tests for input validation, exact prefix preservation, response validation, retry/error behavior, timeout, and cancellation.
- Added opt-in live Ollama query conformance coverage under `RUN_LIVE_OLLAMA=1`.
- Changed files are limited to the two Embeddings implementation modules and three Embeddings test modules.
- **Tests have not been run in this environment.** Local focused tests, full regression, and `git diff --check` remain required before T280 can close.
- **Current authorized implementation task:** T280 only. Stop after verification handoff; T281 is not authorized.


## T280 — Verification and Closure (2026-11-14)

- T280 verification completed on `feature/t280-embeddings-query-operation`.
- Prepared snapshot `07fe5b8459e72164b02215f126fafef08c909a64` was confirmed
  as an ancestor of the verified head
  `b34a8f3e6d3561354e1022f08d789bc4e2968f80`.
- Focused offline Embeddings suite (Docker, network-disabled): 215 passed.
- Full regression (Docker, Compose network, PostgreSQL and Qdrant healthy):
  1048 passed, 9 skipped.
- `git diff --check` against base
  `09e8989dad844ef9f0b2e28812e2add03f8ec690` was clean.
- Startup/network boundary passed with failing network stubs; `/health`
  returned HTTP 200 and `app.state.embedding_service.embed_query` was present.
- Live Ollama conformance was not run and no live-model verification is
  claimed.
- T280 is closed. No next task was started; T281 is not authorized; PR #11
  remains Draft, open, and unmerged.


## T281 — Vector Storage Generation Identity Amendment (2026-11-23)

- Amendment VS-GI-001 was approved by the project owner.
- Updated specs/rag/knowledge-vector-storage.md with the collection-level identity metadata contract: generation_id, embedding_config_id, and metadata_schema_version=v1.
- Added generation verification requirements, trusted GenerationInfo.embedding_config_id, zero-point generation behavior, fail-closed rules, and full-rebuild policy for legacy generations.
- Added get_active_generation_info() to resolve the active alias to a validated immutable generation snapshot. Retrieval pins the resolved generation ID for the remainder of the invocation to prevent alias-switch time-of-check/time-of-use inconsistencies.
- Updated Retrieval SDD and its task breakdown to compare query/generation embedding identities before search and search only the pinned generation.
- Added the implementation/verification task breakdown VS281-A through VS281-E.
- Documentation-only change. No production code, tests, migrations, Qdrant data, or runtime configuration were changed.
- **Amendment status:** Approved and merged into master via PR #12 (merge commit
  `70143aa8cc8052a6e4c6fb7cb19c2b246de13a1f`).
- **Implementation authorization:** VS281-A was subsequently authorized explicitly
  by the project owner; see the authorization record below.
- **Retrieval implementation:** Blocked until VS281-A through VS281-E are
  individually verified and closed.
- Historical T280 closure is confirmed by master integration commit ce5e54aa940ee63f4859c5a24ac9fe587f755d2d (2026-11-14), which integrated the approved Retrieval SDD, T279 amendment, and verified T280 implementation. This supersedes any earlier pre-merge note in this file that still described PR #11 as open/unmerged.


## VS281-A — Explicit Implementation Authorization (2026-11-24)

- **Task:** VS281-A — Identity contracts and active-generation resolution contract.
- **Specification:** Approved amendment VS-GI-001 in
  `specs/rag/knowledge-vector-storage.md`, especially the identity contracts
  and active-generation snapshot requirements.
- **Task breakdown:** `specs/rag/knowledge-vector-storage-tasks.md`, §8.2.
- **Authorization:** The project owner explicitly authorized implementation
  of VS281-A only on 2026-11-24.
- **Authorized scope:** Implement the amended application-owned identity DTOs,
  the application-owned active-generation resolution contract/result/error
  contract, pinned-generation identity contract for future Retrieval use, and
  appropriate boundary validation/tests exactly as specified in §8.2.
- **Explicit exclusions:** Do not start VS281-B or later tasks. Do not add
  Qdrant I/O, collection mutation, Retrieval implementation/search behavior,
  production composition changes, unrelated refactors, or scope expansion.
- **Execution requirements:** Run task-scoped tests; prepare a complete
  implementation handoff; stop without merging. Local verification is a
  separate owner-run gate and must happen before any implementation merge.
- **Handoff status:** Not yet created. The implementation branch, base ref,
  and prepared commit must be recorded after the implementation is prepared.
  Do not represent this authorization record as an implementation handoff.
- **Current authorized implementation task:** VS281-A only.
- **Next task:** VS281-B remains unauthorized and blocked until VS281-A is
  handed off, locally verified, reviewed, merged, and closed.
- **Retrieval:** Remains blocked until VS281-A through VS281-E are individually
  verified and closed.


## VS281-A — Owner-run verification result (2026-11-24)

- The owner reran the authoritative `verify-task` workflow after the feature branch became available on `origin`.
- Remote tip, `origin/feature/vs281-a-identity-contracts`, and local HEAD all matched `0407349` (`docs(state): record VS281-A implementation handoff`). Prepared implementation commit `1445243df3cacf0824082cd16e7bee182a3df2e6` remained an ancestor of HEAD. Working tree was clean.
- Focused offline contract tests: **77 passed**. `docker compose config --quiet` passed; PostgreSQL and Qdrant became healthy.
- Full regression: **14 failed, 1057 passed, 9 skipped** (exit 1). Twelve failures came from legacy `VerifyGenerationRequest` call sites missing the newly required `expected_point_count`; two failures came from the Qdrant adapter constructing `GenerationInfo` without `embedding_config_id`. Adapter code also still constructs `GenerationVerificationResult` and `VerifyGenerationRequest` without the new identity field.
- The failures require downstream adapter/fixture changes assigned to VS281-C and VS281-D, and cannot be fixed within the approved contract-only VS281-A scope. The verify-task workflow correctly stopped.
- No code/specification change, commit, handoff closure, merge, or next-task authorization resulted from this verification. VS281-A remains **open and unverified**; VS281-B–E remain unauthorized.
- Verification report is recorded as evidence, not as a passing result.

## VS281 — Cumulative verification amendment (2026-11-24)

- The owner-approved documentation was merged to master through PR #14 (merge commit `d9621aaf2e8fc0f124cb90423d387d51fc6aca55`).
- Proposal: keep VS281-A→B→C→D→E dependency order and separate per-task authorization, but execute on one cumulative integration branch; permit only explicitly attributed downstream failures as deferred diagnostics during A–D; require focused/task-specific checks to pass for each task; require Qdrant integration plus a fully green full regression at E; prepare one cumulative PR only after E.
- The approved protocol does **not** alter fail-closed identity semantics, close VS281-A, or authorize VS281-B. VS281-A remains the only authorized implementation task.


## VS281 — Cumulative verification protocol approval (2026-11-24)

- The project owner explicitly approved the proposed cumulative implementation and verification protocol documented in §8.8 of `specs/rag/knowledge-vector-storage-tasks.md` and §7.5 of `specs/rag/knowledge-retrieval-tasks.md`.
- The approval changes only execution, verification, and merge sequencing. VS-GI-001 identity semantics, VS281-A–E scope/acceptance criteria, dependency order, fail-closed behavior, and separate per-task authorization remain unchanged.
- VS281-A remains open and unverified pending task-scoped re-verification under the approved protocol. VS281-B–E are not authorized. Retrieval remains blocked until the final VS281-E integration gate and cumulative merge/closure are complete.
- The approved documentation was merged to master through PR #14 (merge commit `d9621aaf2e8fc0f124cb90423d387d51fc6aca55`). No implementation task beyond VS281-A is authorized.
## VS281-A — Implementation Handoff (2026-11-24)

- **Task ID:** VS281-A — Identity contracts and active-generation resolution
  contract.
- **Approved specification reference:** `specs/rag/knowledge-vector-storage.md`,
  Amendment VS-GI-001, especially §11.4–§11.6 and §11.9. Approved task
  breakdown: `specs/rag/knowledge-vector-storage-tasks.md`, §8.2.
- **Base ref / SHA (post-rebase):** `082be660e3267eb2243343614d3c27e32c84ef79`
  (latest `origin/master`, including PR #14 and the finalized cumulative
  protocol documentation). Pre-rebase base:
  `2f55f240a12dc48372b4a1c7579a4aa596b2833e`.
- **Implementation branch:** `feature/vs281-a-identity-contracts`.
- **Prepared implementation commit (post-rebase):**
  `8163b239195dc0da17793bb6f696ea7dc90acb32`
  (`feat(rag): amend vector storage identity contracts for VS281-A`).
  Pre-rebase commit: `1445243df3cacf0824082cd16e7bee182a3df2e6`.
- **Rebased handoff commit:** `50b3dddb38078dc89a542576b5f3c5353973ba45`
  (`docs(state): record VS281-A implementation handoff`, after rebase).
- **Branch head:** this anchor-record commit on
  `feature/vs281-a-identity-contracts`; exact SHA is reported in the final
  verification report and is available as `HEAD`. Pre-rebase handoff commit was
  `040734969fd65eef821a36b7f2561a68a45da703`.
- **Handoff status:** Prepared only. Local `verify-task` verification is
  PENDING and must be run by the owner before any merge. Nothing was merged;
  VS281-B remains unauthorized.
- **Changed files (prepared commit):**
  `src/app/rag/vector_storage/contracts.py`,
  `src/app/rag/vector_storage/__init__.py`,
  `tests/rag/vector_storage/test_contracts.py`,
  `tests/rag/vector_storage/test_errors.py`. This documentation-only
  handoff record follows in a separate commit.
- **Scope delivered:** `VerifyGenerationRequest`,
  `GenerationVerificationResult`, and `GenerationInfo` now carry a required
  `embedding_config_id` validated as exactly 64 lowercase hexadecimal
  characters; required fields mean missing values fail closed. New frozen
  `PinnedGenerationIdentity` carries the validated generation and embedding
  identities for a future Retrieval invocation; `GenerationInfo.pinned_identity()`
  derives it without search behavior. `VectorStore` gains the no-argument
  `get_active_generation_info()` operation returning `GenerationInfo` with
  `is_active=True`; its documented error contract reuses
  `VECTOR_GENERATION_NOT_FOUND` for a missing alias/target and
  `VECTOR_GENERATION_BUILD_FAILED` for malformed/invalid identity. New contracts
  are exported through `app.rag.vector_storage`. No Qdrant SDK type appears in
  application contracts.
- **Tests and actual results:**
  - Focused offline contract suite:
    `docker run --rm --network none -v "$PWD:/app" -w /app
    ai-customer-support-t280-verify:local python -m pytest -q
    tests/rag/vector_storage/test_contracts.py
    tests/rag/vector_storage/test_errors.py`
    → **77 passed, exit 0** (final rerun after three in-scope new-test
    assertion corrections; the first run was 3 failed, 74 passed).
  - Full regression:
    `docker run --rm --network ai-customer-support_default
    --add-host host.docker.internal:host-gateway --env-file .env
    -v "$PWD:/app" -w /app ai-customer-support-t280-verify:local
    python -m pytest tests -q` with PostgreSQL and Qdrant healthy
    → **14 failed, 1057 passed, 9 skipped, exit 1**. All 14 failures are in
    `tests/rag/vector_storage/test_generation_lifecycle.py` and
    `tests/rag/vector_storage/test_generation_management.py`: the existing
    Qdrant adapter still constructs the amended DTOs without the new required
    `embedding_config_id`, so construction fails and is normalized to
    `VectorStoreServiceError`. This is the staged adapter work explicitly
    reserved for VS281-C (verification identity/cache) and VS281-D (validated
    GenerationInfo and active-alias resolution) and was deliberately not
    changed under the VS281-A exclusions.
  - `git diff --check` against the base → clean, exit 0.
  - Scope review: `git status --short` was clean before the prepared commit;
    the prepared diff touched only the four listed files. No approved
    specification was modified, and no contradiction was discovered.
- **Exclusions respected:** No Qdrant adapter change, no Qdrant I/O, no
  collection creation/metadata/lifecycle change, no Retrieval or search
  behavior, no production composition change, no unrelated refactor, no
  VS281-B work, no merge, and no verification claim.
- **Remaining work:** VS281-C and VS281-D must update the adapter to the
  amended contracts before the full regression suite can pass. Local
  `verify-task` is pending; PR/merge is not requested and must not occur until
  owner-run verification passes and the owner explicitly requests it.


## VS281-A — Task verification under approved cumulative protocol (2026-11-24)

- **Governing protocol:** §8.8 of `specs/rag/knowledge-vector-storage-tasks.md`
  and §7.5 of `specs/rag/knowledge-retrieval-tasks.md`, approved by the owner
  on 2026-11-24 and present on `origin/master` at
  `082be660e3267eb2243343614d3c27e32c84ef79`.
- **Verified branch anchors:** `feature/vs281-a-identity-contracts`; base
  `082be660e3267eb2243343614d3c27e32c84ef79`; prepared implementation commit
  `8163b239195dc0da17793bb6f696ea7dc90acb32`; rebased handoff commit
  `50b3dddb38078dc89a542576b5f3c5353973ba45`; anchor commit
  `9cb46837ac4b4269be4bda9061ed0fd65e3302c1`.
- **Focused offline contract tests:** `docker run --rm --network none -v "$PWD:/app" -w /app ai-customer-support-t280-verify:local python -m pytest -q tests/rag/vector_storage/test_contracts.py tests/rag/vector_storage/test_errors.py` → **77 passed in 0.07s, exit 0**.
- **Scope review:** `git diff --name-status 082be66...HEAD -- src tests` shows
  only `src/app/rag/vector_storage/contracts.py`,
  `src/app/rag/vector_storage/__init__.py`,
  `tests/rag/vector_storage/test_contracts.py`, and
  `tests/rag/vector_storage/test_errors.py`. The rebased `src`/`tests` patch is
  byte-identical to the pre-rebase patch (`diff` exit 0). No Qdrant adapter
  change, no Qdrant I/O, no collection/lifecycle change, no Retrieval/search,
  no production composition change, and no VS281-B–E implementation entered the
  branch. No fallback/default embedding identity value was introduced (source
  grep clean); required fields and the 64-lowercase-hex validation remain.
- **`git diff --check`:** `git diff --check 082be66...HEAD` → exit 0, clean.
- **Docker/runtime evidence:** verify image
  `ai-customer-support-t280-verify:local` present
  (`sha256:a8275cab5d3d82c3dfeb930c06968ea8b5065b98ef567266a4b10b3925497bf0`);
  `docker compose config --quiet` exit 0; `docker compose up -d postgres qdrant`
  exit 0; both containers reported `healthy` before the regression. Focused
  suite used `--network none` to verify the offline boundary.
- **Full regression (DIAGNOSTIC — RED, not green):**
  `docker run --rm --network ai-customer-support_default --add-host host.docker.internal:host-gateway --env-file .env -v "$PWD:/app" -w /app ai-customer-support-t280-verify:local python -m pytest tests -q` → **14 failed, 1057 passed, 9 skipped in 19.08s, exit 1**.
- **Deferred integration failures — every one proven to be an exclusively
  downstream VS281 dependency gap (owner VS281-C, §8.4):**
  - `tests/rag/vector_storage/test_generation_lifecycle.py::test_verify_generation_returns_result_only_for_matching_schema_and_count`
  - `tests/rag/vector_storage/test_generation_lifecycle.py::test_verify_generation_rejects_missing_or_incompatible_generation[None-3]`
  - `tests/rag/vector_storage/test_generation_lifecycle.py::test_verify_generation_rejects_missing_or_incompatible_generation[collection1-3]`
  - `tests/rag/vector_storage/test_generation_lifecycle.py::test_verify_generation_rejects_missing_or_incompatible_generation[collection2-3]`
  - `tests/rag/vector_storage/test_generation_lifecycle.py::test_verify_generation_rejects_missing_or_incompatible_generation[collection3-3]`
  - `tests/rag/vector_storage/test_generation_lifecycle.py::test_first_activation_creates_the_fixed_alias_atomically`
  - `tests/rag/vector_storage/test_generation_lifecycle.py::test_replacement_activation_atomically_retains_previous_generation`
  - `tests/rag/vector_storage/test_generation_lifecycle.py::test_activation_reverifies_generation_before_alias_update`
  - `tests/rag/vector_storage/test_generation_lifecycle.py::test_failed_atomic_alias_operation_preserves_previous_active_generation`
  - `tests/rag/vector_storage/test_generation_lifecycle.py::test_lost_alias_response_is_reconciled_against_server_state`
  - `tests/rag/vector_storage/test_generation_lifecycle.py::test_unconfirmed_alias_operation_without_state_change_is_not_success`
  - `tests/rag/vector_storage/test_generation_lifecycle.py::test_upsert_invalidates_prior_verification_before_activation`
  - Exact signature for all 12: `TypeError: VerifyGenerationRequest.__init__() missing 1 required positional argument: 'expected_point_count'`, from legacy two-argument call sites (`test_generation_lifecycle.py` lines 118, 150, 167, 185, 200, 216, 227, 238, 249) and the adapter's internal call at `qdrant_adapter.py:520`. VS281-C §8.4 owns supplying the validated embedding identity and updating verification/activation behavior and its adapter tests. The adapter also still constructs `GenerationVerificationResult` at `qdrant_adapter.py:464` without the new field, which VS281-C must resolve.
- **Deferred integration failures — owner VS281-D, §8.5:**
  - `tests/rag/vector_storage/test_generation_management.py::test_get_generation_info_returns_actual_metadata_and_exact_count`
  - `tests/rag/vector_storage/test_generation_management.py::test_get_generation_info_marks_inactive_generation`
  - Exact signature for both: `TypeError: GenerationInfo.__init__() missing 1 required positional argument: 'embedding_config_id'` at `src/app/rag/vector_storage/qdrant_adapter.py:671`, normalized to `app.rag.vector_storage.exceptions.VectorStoreServiceError: Qdrant request failed` at `qdrant_adapter.py:682`. VS281-D §8.5 owns returning `GenerationInfo.embedding_config_id` from validated collection metadata and implementing `get_active_generation_info()`.
- **No unrelated regression failure:** all 14 failures are confined to the two
  vector-storage adapter test modules named above (12 + 2); no other test in
  the 1057 passed / 9 skipped failed.
- **Verdict:** VS281-A **meets the amended task-verification criteria** of §8.8:
  its own acceptance criteria and focused tests pass, scope is clean,
  `git diff --check` passes, and every full-regression failure is demonstrated
  to be an expected downstream dependency gap with an owning task. The full
  regression remains **red** and is retained as evidence, not represented as a
  passing result. No in-scope defect was found, so no fix was applied.
- **Handoff status:** VS281-A is **task-verified under §8.8**. This supersedes
  the earlier `PENDING` status above. The overall VS-GI-001 amendment and the
  cumulative branch remain **open**; VS281-B–E remain unauthorized; VS281-E is
  the final integration gate. No merge, PR, next task, or authorization was
  performed.
- **Final verification commit:** this commit (HEAD of
  `feature/vs281-a-identity-contracts`; exact SHA in the final verification
  report and available via `git rev-parse HEAD`).

## VS281-B — Explicit implementation authorization (2026-11-24)

- **Owner authorization:** The project owner explicitly authorized **VS281-B — Atomic collection metadata creation** on 2026-11-24. This authorization covers VS281-B only; it does not authorize VS281-C, VS281-D, or VS281-E.
- **Governing specification and protocol:** Approved VS-GI-001 in `specs/rag/knowledge-vector-storage.md`; task scope in `specs/rag/knowledge-vector-storage-tasks.md` §8.3; cumulative implementation and verification protocol in §8.8.
- **Prerequisite:** VS281-A is task-verified under §8.8. Its focused offline tests passed (77); the full regression remains diagnostic RED (14 failed, 1057 passed, 9 skipped), with all failures documented as downstream gaps owned by VS281-C (12) and VS281-D (2).
- **Cumulative branch:** Continue only on `feature/vs281-a-identity-contracts`. The verified VS281-A handoff head before this authorization record is `d537cbe2f648397a4d29ced9ac30b9bca29e6a0b`. Preserve the A commits and create a distinct prepared implementation/handoff for B on this same branch.
- **Authorized B scope:** Build the exact three-field collection metadata object from `CreateGenerationRequest`; pass it atomically in the same Qdrant collection-creation operation; preserve collection name, vector configuration, and payload-index behavior; add focused adapter tests for exact mapping, create failure, and absence of post-create metadata mutation.
- **Explicit exclusions:** No metadata update/repair/backfill; no verification identity validation owned by C; no GenerationInfo or active-alias resolution owned by D; no Retrieval/search implementation; no task beyond B; no intermediate merge or PR.
- **Execution state:** B is authorized but implementation has not yet been reported or verified. After B implementation, run its focused tests, record the full-regression diagnostic and classify only proven downstream failures under §8.8, review scope and `git diff --check`, prepare the B handoff, and STOP for owner review. Do not start C automatically.



## VS281-B — Implementation Handoff (2026-11-24)

- **Task ID:** VS281-B — Atomic collection metadata creation.
- **Authorization:** Explicit owner authorization recorded on this cumulative
  branch in `specs/project-state.md` (commit `6b10843`) and
  `specs/rag/knowledge-vector-storage-tasks.md` (commit `9598bce`).
- **Approved specification reference:** `specs/rag/knowledge-vector-storage.md`,
  Amendment VS-GI-001 §11.2 and §11.3 (exact three-field collection metadata,
  atomic creation, no post-create metadata write). Task scope:
  `specs/rag/knowledge-vector-storage-tasks.md` §8.3; governing protocol §8.8.
- **Cumulative branch:** `feature/vs281-a-identity-contracts`.
- **Base / anchor:** authorization head
  `9598bce397b961b8f2f831205f55357e26f734ef` (VS281-A verification head was
  `d537cbe2f648397a4d29ced9ac30b9bca29e6a0b`; VS281-A remains present and
  task-verified under §8.8).
- **Prepared implementation commit:**
  `99e3f52d1be3b63693445a54bba0a989a90b5a00`
  (`feat(rag): add atomic collection identity metadata for VS281-B`).
- **Handoff status:** Prepared only. Owner review and local `verify-task`
  verification are **PENDING**. VS281-B is **not** marked task-verified by this
  record; VS281-C, VS281-D, and VS281-E remain unauthorized. No merge or PR.
- **Changed files (prepared commit):**
  `src/app/rag/vector_storage/qdrant_adapter.py`,
  `tests/rag/vector_storage/test_generation_build.py`. This
  documentation-only handoff follows in a separate commit.
- **Scope delivered:** `create_generation` now builds the exact three-field
  metadata object from the validated `CreateGenerationRequest` —
  `generation_id`, `embedding_config_id`, and `metadata_schema_version: "v1"` —
  via the private `_generation_metadata()` helper and passes it as the `metadata`
  argument of the same `client.create_collection(...)` call. Collection naming,
  vector configuration, payload indexes, and normalized errors are unchanged.
  No metadata update/repair/backfill path was added; invalid identity still
  fails closed at contract construction, and non-application requests are
  rejected before Qdrant I/O.
- **Focused offline tests:**
  `docker run --rm --network none -v "$PWD:/app" -w /app ai-customer-support-t280-verify:local python -m pytest -q tests/rag/vector_storage/test_generation_build.py tests/rag/vector_storage/test_contracts.py tests/rag/vector_storage/test_errors.py`
  → **90 passed in 0.69s, exit 0** (after one in-scope test-variable correction:
  the first run was 1 failed, 89 passed). New coverage: exact three-field
  metadata mapping, successful atomic creation with no follow-up write,
  invalid-identity rejection before Qdrant I/O, non-application request
  rejection before Qdrant I/O, and no metadata write on create failure or
  normalized transport failure.
- **Full regression (DIAGNOSTIC — RED, not green):**
  `docker run --rm --network ai-customer-support_default --add-host host.docker.internal:host-gateway --env-file .env -v "$PWD:/app" -w /app ai-customer-support-t280-verify:local python -m pytest tests -q`
  with PostgreSQL and Qdrant healthy
  → **14 failed, 1061 passed, 9 skipped in 19.05s, exit 1**. The passed count
  increased from VS281-A's 1057 to 1061 (the four new B tests). The failing
  test set and error signatures are byte-identical to VS281-A's verified
  deferred failures; there is no new or unrelated regression.
- **Deferred integration failures (unchanged from VS281-A, owned downstream):**
  - **VS281-C (§8.4), 12 failures** in
    `tests/rag/vector_storage/test_generation_lifecycle.py`:
    `test_verify_generation_returns_result_only_for_matching_schema_and_count`,
    `test_verify_generation_rejects_missing_or_incompatible_generation[None-3]`,
    `[collection1-3]`, `[collection2-3]`, `[collection3-3]`,
    `test_first_activation_creates_the_fixed_alias_atomically`,
    `test_replacement_activation_atomically_retains_previous_generation`,
    `test_activation_reverifies_generation_before_alias_update`,
    `test_failed_atomic_alias_operation_preserves_previous_active_generation`,
    `test_lost_alias_response_is_reconciled_against_server_state`,
    `test_unconfirmed_alias_operation_without_state_change_is_not_success`,
    `test_upsert_invalidates_prior_verification_before_activation`.
    Signature: `TypeError: VerifyGenerationRequest.__init__() missing 1 required positional argument: 'expected_point_count'`.
  - **VS281-D (§8.5), 2 failures** in
    `tests/rag/vector_storage/test_generation_management.py`:
    `test_get_generation_info_returns_actual_metadata_and_exact_count`,
    `test_get_generation_info_marks_inactive_generation`.
    Signature: `TypeError: GenerationInfo.__init__() missing 1 required positional argument: 'embedding_config_id'` at `qdrant_adapter.py:682`, normalized to `VectorStoreServiceError: Qdrant request failed`.
- **Runtime evidence:** verify image
  `ai-customer-support-t280-verify:local` present; `docker compose config --quiet`
  exit 0; `docker compose up -d postgres qdrant` exit 0; both containers healthy
  before regression. Temporary containers were removed afterward.
- **`git diff --check`:** clean, exit 0 against the authorization head.
- **Scope review:** the prepared commit touches only the adapter and its
  focused build test module. No verification identity validation (C), no
  `GenerationInfo`/active-alias work (D), no Retrieval/search, no unrelated
  refactor, no metadata mutation API, and no fallback/default identity.
- **Exclusions respected:** no C/D/E implementation, no merge, no PR, no master
  update, and no claim of final amendment closure.
- **Remaining work:** owner review, then local `verify-task` under §8.8. VS281-C
  and VS281-D remain the only owners of the deferred full-regression failures.


## VS281-B — Task verification under approved cumulative protocol (2026-11-24)

- **Governing protocol:** §8.8 of `specs/rag/knowledge-vector-storage-tasks.md`
  and §7.5 of `specs/rag/knowledge-retrieval-tasks.md`, approved 2026-11-24.
- **Verified anchors:** branch `feature/vs281-a-identity-contracts`; base /
  authorization head `9598bce397b961b8f2f831205f55357e26f734ef`; prepared
  implementation commit `99e3f52d1be3b63693445a54bba0a989a90b5a00`; B handoff
  commit `15639b44fada13668f49c331893688e7e2777712`. Fetched the exact branch;
  local HEAD and `origin/` tip matched; working tree clean. Prepared commit is
  an ancestor of HEAD.
- **Focused offline tests:**
  `docker run --rm --network none -v "$PWD:/app" -w /app ai-customer-support-t280-verify:local python -m pytest -q tests/rag/vector_storage/test_generation_build.py tests/rag/vector_storage/test_contracts.py tests/rag/vector_storage/test_errors.py`
  → **90 passed in 1.02s, exit 0** (offline boundary verified with `--network none`).
- **Scope review:** `git diff --name-status 9598bce...HEAD` shows only
  `src/app/rag/vector_storage/qdrant_adapter.py`,
  `tests/rag/vector_storage/test_generation_build.py`, and
  `specs/project-state.md`. The only `create_collection(` call in the adapter
  passes `metadata=_generation_metadata(request)`, producing exactly the three
  approved fields. No metadata mutation/repair/backfill API exists (the only
  other `update_*` call is the pre-existing alias update in activation). No
  verification identity validation (C), no `GenerationInfo`/active-alias work
  (D), no Retrieval/search, no unrelated refactor, and no fallback/default
  identity. No secret-like content in the diff.
- **`git diff --check`:** `git diff --check 9598bce...HEAD` → exit 0, clean.
- **Docker/runtime evidence:** verify image
  `ai-customer-support-t280-verify:local` present
  (`sha256:a8275cab5d3d82c3dfeb930c06968ea8b5065b98ef567266a4b10b3925497bf0`);
  `docker compose config --quiet` exit 0; `docker compose up -d postgres qdrant`
  exit 0; both containers reported `healthy` before the regression. Temporary
  containers were removed afterward.
- **Full regression (DIAGNOSTIC — RED, not green):**
  `docker run --rm --network ai-customer-support_default --add-host host.docker.internal:host-gateway --env-file .env -v "$PWD:/app" -w /app ai-customer-support-t280-verify:local python -m pytest tests -q`
  → **14 failed, 1061 passed, 9 skipped in 16.84s, exit 1**.
- **Deferred integration failures — every failure proven exclusively downstream
  and byte-identical to VS281-A's verified deferred set (14 total):**
  - **VS281-C (§8.4), 12 failures** in
    `tests/rag/vector_storage/test_generation_lifecycle.py`:
    `test_verify_generation_returns_result_only_for_matching_schema_and_count`;
    `test_verify_generation_rejects_missing_or_incompatible_generation[None-3]`,
    `[collection1-3]`, `[collection2-3]`, `[collection3-3]`;
    `test_first_activation_creates_the_fixed_alias_atomically`;
    `test_replacement_activation_atomically_retains_previous_generation`;
    `test_activation_reverifies_generation_before_alias_update`;
    `test_failed_atomic_alias_operation_preserves_previous_active_generation`;
    `test_lost_alias_response_is_reconciled_against_server_state`;
    `test_unconfirmed_alias_operation_without_state_change_is_not_success`;
    `test_upsert_invalidates_prior_verification_before_activation`.
    Signature: `TypeError: VerifyGenerationRequest.__init__() missing 1 required positional argument: 'expected_point_count'`.
  - **VS281-D (§8.5), 2 failures** in
    `tests/rag/vector_storage/test_generation_management.py`:
    `test_get_generation_info_returns_actual_metadata_and_exact_count`,
    `test_get_generation_info_marks_inactive_generation`.
    Signature: `TypeError: GenerationInfo.__init__() missing 1 required positional argument: 'embedding_config_id'` at `qdrant_adapter.py:682`, normalized to `VectorStoreServiceError: Qdrant request failed`.
  - A programmatic comparison of the VS281-A and VS281-B failure logs confirmed
    the identical test set and identical signatures; no unrelated failure
    exists, so no condition blocks VS281-B under §8.8.
- **Verdict:** VS281-B **meets the amended task-verification criteria** of §8.8:
  its own acceptance criteria and focused tests pass, scope is clean,
  `git diff --check` passes, and every full-regression failure is demonstrated
  to be an expected downstream dependency gap with an owning task. The full
  regression remains **red** and is retained as evidence, never described as
  green. No in-scope defect was found, so no fix was applied.
- **Handoff status:** VS281-B is **task-verified under §8.8**; this supersedes
  the earlier `PENDING` status above. The overall VS-GI-001 amendment and the
  cumulative branch remain **open**; VS281-C, VS281-D, and VS281-E remain
  unauthorized; VS281-E is the final integration gate. No merge, PR, or next
  task was performed.
- **Final verification commit:** this commit (HEAD of
  `feature/vs281-a-identity-contracts`; exact SHA available via
  `git rev-parse HEAD` and in the final verification report).


## VS281-C — Explicit implementation authorization (2026-11-24)

- **Owner authorization:** The project owner explicitly authorized VS281-C only in the conversation on 2026-11-24.
- **Task:** VS281-C — Generation verification identity validation, exactly as defined in `specs/rag/knowledge-vector-storage-tasks.md` §8.4.
- **Cumulative integration branch:** `feature/vs281-a-identity-contracts` (continue the existing branch; do not create a new branch).
- **Prior verified task anchor:** VS281-B verification head `0004c14c50bfe8891b0a71b9da4bcbada1468d81`.
- **Authorization head:** `c10fb17584f49321aa315a895448a3094c7be1a8` (the §8.7 gate update authorizing VS281-C only).
- **Authorized scope:** Read and validate collection metadata during generation verification; compare stored generation ID and embedding config ID with the request; preserve existing dimension, Cosine distance, exact point-count, and verification-cache behavior only where valid under VS-GI-001; return `GenerationVerificationResult` with validated embedding identity; implement and test all §8.4 acceptance criteria.
- **Explicit exclusions:** No VS281-D or VS281-E work, no Retrieval/search implementation, no metadata repair/update/backfill, no fallback/default identity, no PR, no merge, and no master update. Do not alter acceptance criteria or start another task.
- **Execution rule:** Prepare the VS281-C implementation and handoff on the same cumulative branch, run focused offline tests and the diagnostic full regression as required by §8.8, record any downstream failures exactly, then STOP for owner review and local `verify-task`.


## VS281-C — Implementation Handoff (2026-11-24)

- **Task ID:** VS281-C — Generation Verification Identity Validation.
- **Authorization:** Explicit owner authorization recorded on this cumulative
  branch in `specs/project-state.md` (commit `f2cd687`) and
  `specs/rag/knowledge-vector-storage-tasks.md` (commit `c10fb17`, §8.7). Only
  VS281-C was authorized.
- **Approved specification reference:** `specs/rag/knowledge-vector-storage.md`,
  Amendment VS-GI-001 §§11.2, 11.4, 11.9 (collection metadata contract,
  verification requirements, error behavior). Task scope:
  `specs/rag/knowledge-vector-storage-tasks.md` §8.4; governing protocol §8.8.
- **Cumulative branch:** `feature/vs281-a-identity-contracts`. No new branch,
  PR, merge, or master update was created.
- **Authorization base / head:** `f2cd687ef8303f605c07675d392e33254d04eeae`
  (VS281-C authorization head; the VS281-B verified head
  `0004c14c50bfe8891b0a71b9da4bcbada1468d81` remains present and task-verified
  under §8.8). Working tree was clean and HEAD matched the authorization head
  before implementation; the remote fetch was fast-forwarded to that head only.
- **Prepared implementation commit:**
  `bf2f37b135b963e36bdbd0c2f53062caa130223a`
  (`feat(rag): validate generation identity metadata during verification`).
- **Handoff commit:** this commit (HEAD of `feature/vs281-a-identity-contracts`
  after this update; exact SHA via `git rev-parse HEAD` and in the final report).
- **Files changed (implementation commit):**
  - `src/app/rag/vector_storage/qdrant_adapter.py`
  - `tests/rag/vector_storage/test_generation_lifecycle.py`
  - `tests/rag/vector_storage/test_qdrant_integration.py`
  - `specs/project-state.md` (this handoff record only, in the separate commit).
- **Implementation summary:**
  - `verify_generation()` now reads collection-level metadata from
    `collection.config.metadata` (the location used by the pinned
    `qdrant-client==1.20.0` typed response and real Qdrant REST response). It
    requires exactly the three approved §11.2 fields, validates both IDs as 64
    lowercase hex digits using the approved contracts pattern, requires schema
    version `v1`, requires the stored generation ID and embedding config ID to
    equal the request, and rejects every missing/malformed/incomplete/unsupported/
    mismatched case as `VECTOR_GENERATION_BUILD_FAILED`. No identity is inferred
    from collection names, point payloads, vector dimensions, or cached state.
  - A genuinely missing collection (Qdrant HTTP 404 on `get_collection`) is
    translated to `VECTOR_GENERATION_NOT_FOUND` before the build-failure
    normalization; generic non-404 read failures retain the existing
    `VECTOR_GENERATION_BUILD_FAILED` behavior.
  - All existing vector dimension, Cosine distance, and exact `Count(exact=True)`
    point-count checks are unchanged, including valid zero-point support.
  - `GenerationVerificationResult` now carries the validated
    `embedding_config_id`; the result is still returned only after every check
    succeeds, never partially.
  - The application-owned verification cache now stores the complete
    `VerifyGenerationRequest` (generation ID, embedding config ID, expected
    count) instead of a bare count. `activate_generation()` re-verification
    reuses that exact cached request, so the previously verified embedding
    identity cannot be dropped, defaulted, or replaced at activation time. The
    activation precondition is unchanged, failed verification never populates
    it, upserts/create still invalidate it, and no contract change was needed.
- **Required scenario coverage (all 20):** focused lifecycle tests cover valid
  metadata and matching identity; missing metadata; each missing field;
  malformed generation/embedding digests; unsupported schema; stored generation
  ID mismatch; stored embedding ID mismatch; valid and invalid zero-point
  generations; exact count mismatch; vector dimension/distance failures;
  genuine not-found; failed verification leaving no activation precondition;
  failed activation re-verification preserving the active alias; validated
  identity in the result; upsert invalidation; and activation re-verification
  using the exact previously verified request (captured with a spy). Metadata
  failures assert `VECTOR_GENERATION_BUILD_FAILED` plus no count call, no alias
  operation, and no alias read; not-found asserts
  `VECTOR_GENERATION_NOT_FOUND` and the same absence of side effects.
- **Focused offline tests (exact commands and results):**
  `docker run --rm --network none -v "$PWD:/app" -w /app ai-customer-support-t280-verify:local python -m pytest -q tests/rag/vector_storage/test_generation_lifecycle.py tests/rag/vector_storage/test_contracts.py tests/rag/vector_storage/test_generation_build.py tests/rag/vector_storage/test_errors.py tests/rag/vector_storage/test_qdrant_adapter.py tests/rag/vector_storage/test_qdrant_integration.py`
  → **173 passed, 1 skipped in 0.76s, exit 0** (`--network none` verifies the
  offline boundary; the skip is the opt-in Qdrant integration test).
- **Additional real-client probe (diagnostic, not a test-suite change):** against
  the healthy local Qdrant with `qdrant-client==1.20.0`, a 768-dim Cosine
  collection with valid `config.metadata` verified successfully and returned the
  validated embedding identity, while a collection with a mismatched stored
  embedding ID was rejected with `VECTOR_GENERATION_BUILD_FAILED`. All temporary
  probe collections were deleted afterward.
- **Docker/runtime evidence:** `docker compose up -d postgres qdrant` exit 0;
  both containers reported `healthy` before the regression. Temporary
  containers were removed after verification.
- **Full regression (DIAGNOSTIC — RED, not green):**
  `docker run --rm --network ai-customer-support_default --add-host host.docker.internal:host-gateway --env-file .env -v "$PWD:/app" -w /app ai-customer-support-t280-verify:local python -m pytest tests -q`
  → **2 failed, 1090 passed, 9 skipped in 18.89s, exit 1**.
- **Remaining deferred failures (all owned by VS281-D §8.5, compared with the
  verified VS281-B baseline):**
  - `tests/rag/vector_storage/test_generation_management.py::test_get_generation_info_returns_actual_metadata_and_exact_count`
  - `tests/rag/vector_storage/test_generation_management.py::test_get_generation_info_marks_inactive_generation`
  - Both signatures are byte-identical to the VS281-B baseline:
    `TypeError: GenerationInfo.__init__() missing 1 required positional argument: 'embedding_config_id'` → `VectorStoreServiceError: Qdrant request failed`.
  - The VS281-B baseline had 14 failures; the 12 VS281-C-owned lifecycle
    `VerifyGenerationRequest.__init__() missing 1 required positional argument: 'expected_point_count'` failures are now resolved. No new or unrelated
    failure exists. The full regression remains red and is retained as evidence.
- **Scope review against `f2cd687...`:** `git diff --name-status` shows only the
  adapter and the two vector-storage test modules in the implementation commit.
  No metadata update/repair/backfill/migration API exists; no fallback, default,
  or inferred identity; no change to `get_generation_info`,
  `get_active_generation_info`, `GenerationInfo`, or alias resolution (VS281-D);
  no final integration/amendment closure (VS281-E); no Retrieval or search,
  endpoint, or application API work; no unrelated refactor; no contract-semantics
  change; no secret-like content in the diff.
- **`git diff --check`:** `git diff --check f2cd687...` → exit 0, clean.
- **Task status:** prepared/handoff pending owner verification. Do **not** claim
  VS281-C is task-verified. The owner will run local `verify-task` separately.
  VS281-D and VS281-E remain unauthorized; VS281-E is the final integration gate.


## VS281-C — Task verification under approved cumulative protocol (2026-11-24)

- **Governing protocol:** §8.8 of `specs/rag/knowledge-vector-storage-tasks.md`
  and §7.5 of `specs/rag/knowledge-retrieval-tasks.md`, approved 2026-11-24.
- **Verified anchors:** branch `feature/vs281-a-identity-contracts`; base /
  authorization head `f2cd687ef8303f605c07675d392e33254d04eeae`; prepared
  implementation commit `bf2f37b135b963e36bdbd0c2f53062caa130223a`; C handoff
  commit `9ea7a734ff0d6f6cf8a6aa182c9cc33d31f88b20`. Fetched the exact branch;
  local HEAD and `origin/` tip matched; working tree clean; prepared commit is
  an ancestor of HEAD.
- **Focused offline tests (re-run by verify-task):**
  `docker run --rm --network none -v "$PWD:/app" -w /app ai-customer-support-t280-verify:local python -m pytest -q tests/rag/vector_storage/test_generation_lifecycle.py tests/rag/vector_storage/test_contracts.py tests/rag/vector_storage/test_generation_build.py tests/rag/vector_storage/test_errors.py tests/rag/vector_storage/test_qdrant_adapter.py tests/rag/vector_storage/test_qdrant_integration.py`
  → **173 passed, 1 skipped in 0.77s, exit 0** (`--network none` confirms the
  offline boundary; the lone skip is the opt-in Qdrant integration test).
- **Scope review:** `git diff --name-status f2cd687...HEAD` shows only
  `src/app/rag/vector_storage/qdrant_adapter.py`,
  `tests/rag/vector_storage/test_generation_lifecycle.py`,
  `tests/rag/vector_storage/test_qdrant_integration.py`, and this state file.
  The production diff adds `config.metadata` validation (exact three §11.2
  fields, both 64-lowercase-hex digests using the approved contracts pattern,
  `v1` schema, stored generation/embedding ID equality), returns
  `VECTOR_GENERATION_NOT_FOUND` for a genuine Qdrant 404 while other failures
  still normalize to `VECTOR_GENERATION_BUILD_FAILED`, returns the validated
  `embedding_config_id` in the result, and preserves identity through activation
  by caching the complete approved `VerifyGenerationRequest` and re-verifying
  with it. Existing dimension/Cosine/exact-count/zero-point/upsert-invalidation
  behavior is unchanged. Negative checks found no metadata mutation/repair/
  backfill/update API, no fallback/default/inferred identity, no VS281-D
  `GenerationInfo`/active-alias resolution, no VS281-E closure, no Retrieval or
  endpoint work, no contract-semantics change, and no secret-like content in the
  diff.
- **`git diff --check`:** `git diff --check f2cd687...HEAD` → exit 0, clean.
- **Docker/runtime evidence:** verify image
  `ai-customer-support-t280-verify:local` present
  (`sha256:a8275cab5d3d82c3dfeb930c06968ea8b5065b98ef567266a4b10b3925497bf0`);
  `docker compose config --quiet` exit 0; `docker compose up -d postgres qdrant`
  exit 0; both containers reported `healthy` before the regression. Temporary
  containers were removed afterward.
- **Task-specific integration check (reproduced):** with the healthy local
  Qdrant and pinned `qdrant-client==1.20.0`, a 768-dim Cosine zero-point
  collection with valid `config.metadata` verified successfully and returned the
  validated embedding identity; a collection with a mismatched stored embedding
  ID was rejected with `VECTOR_GENERATION_BUILD_FAILED`. Both probe collections
  were deleted afterward. This confirms metadata is read from
  `collection.config.metadata`, the location used by the real Qdrant response.
- **Full regression (DIAGNOSTIC — RED, not green):**
  `docker run --rm --network ai-customer-support_default --add-host host.docker.internal:host-gateway --env-file .env -v "$PWD:/app" -w /app ai-customer-support-t280-verify:local python -m pytest tests -q`
  → **2 failed, 1090 passed, 9 skipped in 16.82s, exit 1**.
- **Deferred integration failures — every failure proven exclusively downstream
  and byte-identical to the verified VS281-B baseline (14 failures):**
  - `tests/rag/vector_storage/test_generation_management.py::test_get_generation_info_returns_actual_metadata_and_exact_count`
  - `tests/rag/vector_storage/test_generation_management.py::test_get_generation_info_marks_inactive_generation`
  - Both signatures:
    `TypeError: GenerationInfo.__init__() missing 1 required positional argument: 'embedding_config_id'` → `VectorStoreServiceError: Qdrant request failed`; owner **VS281-D §8.5**.
  - All 12 VS281-C-owned lifecycle failures from the baseline
    (`TypeError: VerifyGenerationRequest.__init__() missing 1 required positional argument: 'expected_point_count'`) are resolved. A programmatic comparison
    confirmed the remaining two are an exact subset of the baseline with
    identical signatures; no unrelated regression exists. The full regression
    remains red and is retained as evidence, never described as green.
- **Verdict:** VS281-C **meets the amended task-verification criteria** of §8.8:
  its own acceptance criteria and focused tests pass, scope is clean,
  `git diff --check` passes, runtime/integration checks pass, and every
  full-regression failure is a demonstrated expected downstream dependency gap
  with an owning task. No in-scope defect was found, so no fix was applied.
- **Handoff status:** VS281-C is **task-verified under §8.8**; this supersedes
  the `prepared/handoff pending owner verification` status above. The overall
  VS-GI-001 amendment and the cumulative branch remain **open**; VS281-D and
  VS281-E remain unauthorized; VS281-E is the final integration gate. No merge,
  PR, next task, or master update was performed.
- **Final verification commit:** this commit (HEAD of
  `feature/vs281-a-identity-contracts`; exact SHA available via
  `git rev-parse HEAD` and in the final verification report).


## VS281-D — Explicit Implementation Authorization (2026-12-05)

- **Task:** VS281-D — Validated generation information and active resolution.
- **Specification:** VS-GI-001 §11.5–§11.6; task breakdown `specs/rag/knowledge-vector-storage-tasks.md` §8.5.
- **Authorization:** The project owner explicitly authorized VS281-D only, in-session on 2026-12-05.
- **Explicit exclusions:** No merge to master, no VS281-E, no search/Retrieval/endpoint work, no metadata repair, no alias or collection mutation.

## VS281-D — Implementation Handoff (2026-12-05)

- **Base:** `feature/vs281-a-identity-contracts` at VS281-C task-verified head `e8ac457`.
- **Scope delivered** (`src/app/rag/vector_storage/qdrant_adapter.py`, `tests/rag/vector_storage/test_generation_management.py`):
  - Metadata validation is factored into `_stored_embedding_config_id`, shared by verification (behavior unchanged) and inspection.
  - `get_generation_info` validates the full §11.2 metadata before returning and sources `embedding_config_id` only from it. Invalid identity raises `VECTOR_GENERATION_BUILD_FAILED`.
  - New `get_active_generation_info()` reads `knowledge_vectors_active` once. An absent alias or missing target maps to `VECTOR_GENERATION_NOT_FOUND`. Malformed alias state or target name maps to `VECTOR_GENERATION_BUILD_FAILED`. It returns the validated snapshot with `is_active=True` and performs no mutation.
  - Shared `_describe_generation` keeps alias-independent reads in one place so both operations apply identical fail-closed rules.
  - Test fixture collections now carry valid §11.2 metadata. The earlier `config=None` inspection test now expects `VECTOR_GENERATION_BUILD_FAILED` per §11.5, a deliberate change to the expected error class for that case. New tests cover valid, zero-point, invalid/malformed metadata, absent alias, missing target, malformed target, single alias read, and no mutation.
- **Focused results (offline venv, Python 3.13, `tests/rag/vector_storage/`):** 255 passed, 1 skipped (opt-in Qdrant integration test).
- **Full regression (offline venv, `tests` excluding `tests/domain`):** 1097 passed, 9 skipped, 1 failed. The failure is `tests/llm/test_ollama_integration.py::test_ollama_real_integration`, which needs a live Ollama endpoint this environment lacks. It is environmental and not a VS281 downstream dependency.
- **Not run in this environment:** `tests/domain` (requires PostgreSQL), Docker Compose, and Qdrant integration. Docker was not reachable.
- **`git diff --check`:** clean.
- **Status:** implementation handoff prepared; owner verification pending. VS281-D is NOT claimed task-verified. VS281-E remains unauthorized. No merge or PR was performed.

## VS281-E — Owner authorization and implementation handoff (2026-12-17)

- **Authorization:** The owner instructed in-session on 2026-12-17 to complete the remaining work in one pass and verify once. Treated as authorization for VS281-E only; Retrieval (T282–T288) stays blocked until the cumulative PR is merged by the owner (§8.8).
- **Delivered:** `tests/rag/vector_storage/test_qdrant_identity_integration.py` (opt-in, `RUN_QDRANT_INTEGRATION=1`): exact metadata readable from Qdrant; verification and `GenerationInfo` expose the same identity; active resolution returns the pinned generation; zero-point generation; mismatched identity fails closed with the alias unchanged; legacy collection without metadata fails closed and is not modified; absent alias/generation map to NOT_FOUND. Tests skip rather than touch a pre-existing active alias.
- **Offline results:** `tests` excluding `tests/domain`: 1097 passed, 14 skipped, 1 failed (`test_ollama_real_integration`, needs live Ollama). `git diff --check` clean.
- **NOT RUN here:** the 5 new Qdrant integration tests (the sandbox could not start the pinned Qdrant v1.20.0 server; Docker unavailable), `tests/domain` (needs PostgreSQL), live Ollama test. **VS281-E is not closed** until the owner runs these.
- **Owner run:** `docker compose up -d qdrant` then `RUN_QDRANT_INTEGRATION=1 QDRANT_URL=http://localhost:6333 pytest tests/rag/vector_storage/ && pytest tests`.

## Owner blanket authorization and cumulative implementation record (2026-12-17)

- **Authorization:** The owner instructed in-session on 2026-12-17: complete the whole project in one pass, add a Claude API provider, and verify once at the end. This is recorded as an explicit owner waiver of the per-task stop-and-authorize gate (§8.8 / §6) for the work below, and of the "no Retrieval before the VS281 merge" ordering, **on one cumulative branch only**. It does NOT waive: owner-run verification, owner approval of the PR, or any merge to master. Nothing below is task-verified until the owner runs the full verification.
- **Branch:** `feature/vs281-a-identity-contracts` (cumulative). One commit per task.

### Claude API provider (owner-requested addition)
- `src/app/llm/providers/claude.py` (Messages API, `x-api-key`, `anthropic-version: 2023-06-01`), `factory.py` (`build_llm_provider`, fail-closed on unknown names), settings `anthropic_api_key`, `anthropic_base_url`, `claude_max_tokens`. 155 LLM tests pass offline. **Never run against the live API** (no key in the sandbox). Claude pricing is not configured; set `LLM_PRICING` to enable cost tracking.

### T282 — Retrieval capacity sizing (recorded under the blanket authorization; review recommended)
- Topology observed: one `uvicorn` process per container (`Dockerfile` CMD, no `--workers`), so effective deployment capacity = replicas × per-process values.
- Chosen per-process values: `RETRIEVAL_MAX_CONCURRENCY=4` (bounds 1–32), `RETRIEVAL_QUEUE_CAPACITY=16` (bounds 0–128), `RETRIEVAL_MAX_QUERY_LENGTH=2000`. Rationale: query embedding goes to one local Ollama model and the search is a single indexed Qdrant call; 4 in flight keeps per-request latency inside the approved 5s/3s/10s budgets with a bounded backlog of 16. **These were not load-measured**; they are conservative defaults pending measurement.

### T283–T287 — Retrieval implementation
- T283/T285/T286: `src/app/rag/retrieval/` (contracts, error taxonomy R-16, `RetrievalService`, deadline 10s/5s/3s, bounded admission, metadata-only event R-17). Flow follows §18.3: one active-generation snapshot, identity check before search, pinned-generation search, all-or-nothing candidate validation.
- T284: typed `VectorStore.search` + `QdrantClientAdapter.search` (`query_points`, server-side `MatchAny` filters, qdrant-client 1.20.0). The two guard tests that asserted the reserved `search` placeholder were updated to reflect T284.
- T287: `RetrievalService` built once in `lifespan` (`app.state.retrieval_service`), no endpoint, no startup I/O.
- Known simplifications: `retry_count` reports only query-embedding retries (storage retries are not surfaced by the store contract); generation resolution and search share one `vector_search_duration_ms`; a stage timeout before the overall deadline carries `TimeoutError` as the cause (no upstream-normalized error exists in that case); the sync store runs in `asyncio.to_thread`, so a timed-out search thread is abandoned, not killed, and is bounded by the Qdrant client's own timeout.
- **Offline results:** `tests` excluding `tests/domain`: 1191 passed, 14 skipped, 1 failed (`test_ollama_real_integration`, needs live Ollama). `git diff --check` clean.

### NOT done / NOT run
- T288 (live Ollama + Qdrant retrieval conformance), VS281-E Qdrant integration tests, `tests/domain` (PostgreSQL): not runnable in this sandbox. Owner must run them.
- Remaining roadmap with **no approved specification**: Phase 4 context construction / source attribution / evaluation / RAG failure handling, Phase 5 Tools, Phase 6 Agent, Phase 7 workflow. Per `specs/mission.md` these are spec-driven; they were not started.

## Draft SDDs for remaining phases (2026-12-17)
- Drafted, **not approved, no implementation authorized**: `specs/rag/knowledge-context-and-attribution.md`, `specs/rag/retrieval-evaluation.md`, `specs/tools/tools.md`, `specs/agent/agent.md`, `specs/workflow/support-workflow.md`.
- Key finding: `RefundService.request_refund(order_id, amount)` performs no ownership check and the project has no end-customer authentication model. The Tools SDD makes a backend-supplied `CallerContext` plus ownership verification mandatory, and flags authentication as a blocking decision (Tools D1).
- Each draft ends with a "Decisions needed" list with recommended defaults for owner approval.

## 2026-12-17 - Owner approval of draft SDDs and implementation handoff (branch `feature/vs281-a-identity-contracts`)

- Owner approved the five draft SDDs (context/attribution, retrieval-evaluation, tools, agent, workflow) with all recommended defaults. Statuses set to approved; implemented as below.
- Implemented: Context builder (`rag/context`), Tools (`tools/`), Agent (`agent/`), Support workflow (`workflow/`, migration `a1b2c3d4e5f6`), API (`POST /v1/support/messages`, HMAC bearer auth), retrieval evaluation runner (`python -m app.rag.evaluation.retrieval`), Claude provider.
- Simplifications and deviations:
  - Auth is minimal HMAC dev-grade, not a production IdP (Tools D1). `POST /v1/dev/token` and `GET /demo` exist only when `APP_ENV=local`.
  - Idempotency is at message level (unique customer/conversation/message id) plus single-use hashed confirmation tokens; no per-tool idempotency-key table. Replay of a proposal omits the token.
  - The agent's unsupported-outcome-claim guard is a regex heuristic tuned to English phrasing.
  - Retrieval limits (concurrency 4, queue 16) are not load-measured; `retry_count` counts embedding retries only.
  - Agent live/scenario evaluation suite is not built. No labeled retrieval evaluation set exists yet (only a 2-line sample).
- Bugs found by tests/smoke: refund tool lost writes without an explicit commit; agent double-neutralized context delimiters; workflow `_claim` returned an expired ORM row (DetachedInstanceError under production session settings). All fixed with regression coverage; the shared test session factory now uses production `expire_on_commit` semantics.
- Verified here: full regression excluding `tests/domain` passes except the live-Ollama test; real-app smoke on SQLite with scripted LLM (token, list orders, refund proposal, confirm, refund row `requested`, `/demo` 200, no-auth 401).
- NOT run here (owner must run): Qdrant integration tests, `tests/domain` on PostgreSQL, migration on PostgreSQL, live Ollama/Claude, docker compose, T288 live conformance. Owner verification is not waived. No merge to `master` without owner approval.
- Run guide: `docs/run-and-verify.md`.

## ACTIVE HANDOFF — Cumulative support-assistant implementation (2026-12-20) — VERIFIED

- **Task ID:** SUPPORT-V1 — cumulative: VS281-D/E, Claude provider, T282–T287 Retrieval, Context/Attribution, Tools, Agent, Support Workflow, Support API, Retrieval Evaluation runner.
- **Approved specification reference:** `specs/rag/knowledge-vector-storage.md` (VS-GI-001), `specs/rag/knowledge-context-and-attribution.md`, `specs/rag/retrieval-evaluation.md`, `specs/tools/tools.md`, `specs/agent/agent.md`, `specs/workflow/support-workflow.md` (all owner-approved with recommended defaults on 2026-12-17).
- **Base ref / SHA:** `082be660e3267eb2243343614d3c27e32c84ef79` (`origin/master`).
- **Implementation branch:** `feature/vs281-a-identity-contracts`.
- **Prepared implementation commit:** `3f1dce952588725287c4b2338932042b45e03a83`.
- **Handoff status:** Verified locally on 2026-12-20. Handoff closed after required evidence passed. Nothing merged.
- **Verification evidence (actual):**
  - Startup/context: `git status --short` clean before verification; on `feature/vs281-a-identity-contracts` at `5c4791d` (`docs(state): record cumulative SUPPORT-V1 active handoff`); prepared commit `3f1dce9` confirmed present and ancestor of HEAD; `git diff --check 082be66...HEAD` clean before the verification fix.
  - Environment: Docker `29.2.1` / Compose `v5.0.2`; built `ai-customer-support-api:latest` and `ai-customer-support-qdrant:v1.20.0` from the handoff branch (`docker compose build api qdrant`, exit 0).
  - Compose/runtime: `docker compose config` exit 0. `docker compose up -d postgres qdrant` healthy (PostgreSQL + Qdrant). Qdrant readiness: `GET http://localhost:6333/readyz` → HTTP 200 `all shards are ready`. Full `docker compose up -d` started API; `GET /health` → HTTP 200 `{"status":"ok"}`. `docker compose down` removed containers/network after smoke checks.
  - Item 1 (Qdrant integration, as specified): `docker run --rm --network ai-customer-support_default -e RUN_QDRANT_INTEGRATION=1 -e QDRANT_URL=http://qdrant:6333 ai-customer-support-api:latest python -m pytest tests/rag/vector_storage/ -q` → `290 passed in 5.28s`, exit 0.
  - Item 3 (PostgreSQL migration): `alembic upgrade head` on the Compose PostgreSQL applied `7605f11b364c -> a1b2c3d4e5f6` (exit 0); `alembic downgrade -1` (exit 0); `alembic upgrade head` re-applied (exit 0); `alembic current` reported `a1b2c3d4e5f6 (head)`.
  - Item 2 (full regression): `docker run --rm --network ai-customer-support_default --add-host host.docker.internal:host-gateway --env-file .env ai-customer-support-api:latest python -m pytest tests -q` → `1325 passed, 14 skipped in 18.92s`, exit 0. Skips: 4 live-Ollama conformance (`RUN_LIVE_OLLAMA=1`), 4 ingestion permission fixtures (root bypasses), 5 VS281-E Qdrant identity integration tests and 1 Qdrant lifecycle integration test (skipped in this run because `RUN_QDRANT_INTEGRATION=1` was not set for the full-regression command; they passed in Item 1). `tests/llm/test_ollama_integration.py` passed (`1 passed`) against the reachable local Ollama.
  - Item 4 (API/demo smoke): `python -m app.devtools.seed` (APP_ENV=local) → `Seeded: alice@example.com, bob@example.com`. `GET /demo` → HTTP 200. Dev token issued for `alice@example.com`. `POST /v1/support/messages` ("I want a refund for my latest order") returned a refund proposal for order #588 / 45.50 with `reason_code=CONFIRMATION_REQUIRED` and a pending confirmation token. No refund row existed before confirm. Confirming created refund row `#391 order_id=588 amount=45.50 status=requested`. Replaying the same confirmation token returned `reason_code=CONFIRMATION_INVALID` ("invalid or has expired") and did not create a duplicate refund row. Asking as Alice about Bob's order #590 returned "I couldn't find any order with ID 590..." (no ownership leak). Unauthenticated `POST /v1/support/messages` returned HTTP 401 `Missing bearer token`. For this smoke only, the API container was restarted with a temporary runtime `AUTH_SECRET` because `.env` did not contain `AUTH_SECRET`; `.env` was not modified.
- **Defect found and fixed during verification (in scope):** `tests/rag/evaluation/test_retrieval_eval.py::test_shipped_sample_dataset_loads` failed in the built image (`FileNotFoundError: /app/evaluation/retrieval/sample.jsonl`) because `Dockerfile` did not copy `evaluation/`. Fixed by adding `COPY evaluation ./evaluation` to `Dockerfile` (commit `b19e2e7`, `fix(docker): include evaluation dataset in image`). After rebuild, `pytest tests/rag/evaluation/test_retrieval_eval.py -q` → `10 passed`; full regression reran to `1325 passed, 14 skipped`.
- **Not run / blockers:** No live Claude API call was made (no API key in environment). `python -m app.rag.evaluation.retrieval evaluation/retrieval/sample.jsonl` was not executed end-to-end against live services (no labeled real corpus; CLI help/load path is covered by tests). Retrieval capacity values remain conservative/unload-measured as recorded. The manual refund smoke used the local Ollama model available in this environment; behavior is LLM-dependent.
- **Remaining work:** Owner review/approval and any explicit merge decision remain owner actions. Retrieval quality evaluation still needs a labeled corpus. Production auth/IdP hardening remains out of scope of this handoff. No next task was started.

## 2026-12-20 - Workflow commands

- Added `/finish-handoff` (records a complete active handoff) and `/smoke` (local end-to-end refund smoke test) as OpenCode commands and skills. `verify-task` now accepts a cumulative handoff only when the handoff states owner approval and lists every task ID, and requires being run from a checkout of the handoff branch.
## 2026-12-20 - Post-merge completion (branch `feature/finish-support-v1`)

- SUPPORT-V1 merged to `master` via PR #15 (owner-verified).
- Added after merge: `python -m app.rag.indexing` (ingest, chunk, embed, build, verify, activate; reuses an existing generation; refuses partial corpora), a sample policy corpus in `knowledge/`, `evaluation/retrieval/starter.jsonl` (17 answerable + 4 unanswerable; written together with the sample corpus, so not independent ground truth), and `python -m app.agent.evaluation` (8 scenarios: write gate, foreign-order lookup/refund, window, injection, grounding; report-only, requires APP_ENV=local). Dockerfile now copies `knowledge/`.
- Tests: indexing 7, agent evaluation 4 (an obedient fake model passes every scenario, showing backend enforcement rather than model behaviour). Live runs against Qdrant/Ollama/Claude NOT executed here; owner must run.
- Remaining gaps: no real labeled retrieval set; auth is dev-grade; no Claude live run; capacity values not load-measured.

## 2026-12-20 - Smoke report findings and agent fix

- Owner smoke run: step 4/12 failed with "No module named" because the Docker image predated the merge (rebuild with `docker compose build api`; `/smoke` now says so). Refund proposal step failed with `LLM_ERROR` then `UNSUPPORTED_OUTCOME_CLAIM` on live local Ollama: the model announced an outcome instead of calling `request_refund`, and the guard (correctly) refused it. Authorization, 401 and demo/health checks passed.
- Change: the agent now gives the model ONE backend correction after an outcome claim (counts as a step) before falling back; LLM failures now log the error class (no content). Not verified against live Ollama; `LLM_ERROR` root cause is unknown (check API logs for the logged class; likely timeout or cold model load, `llm_timeout_seconds` defaults to 30).
## 2026-12-20 - Terminal chat client

- Added `python -m app.devtools.chat` (APP_ENV=local dev client over the HTTP API: /yes, /no, /quit with latency stats) and run-guide sections for terminal use and for the Claude provider (Anthropic Console API key, `LLM_MODEL`). No application behaviour changed.
## 2026-12-20 - Live local refund flow: root cause and time-budget fix (branch `fix/local-refund-e2e`)

- **Base:** `origin/master` `813d8a4`. Live stack: Compose PostgreSQL + Qdrant, host Ollama 0.33.2, `qwen3:8b`. Temporary runtime `AUTH_SECRET`, never written to a file.
- **Both failed requests targeted order #588, which was already fully refunded.** Stored `support_messages`: 07:53 UTC proposal and confirmation for #588 (refund #391, 45.50, `requested`); 10:12 UTC "latest order" -> `LLM_ERROR`, then "order 588" -> `UNSUPPORTED_OUTCOME_CLAIM`. No proposal is the correct result for #588; the fallback replies are not. `seed` does not replenish refunded orders, so the smoke test cannot be repeated on the same order.
- **`LLM_ERROR` = `LLMTimeoutError`** (reproduced; class read from the API log). `qwen3:8b` generates hidden thinking tokens (116-1000 output tokens for a one-line JSON action), so a step takes about 3-18s or more. A traced failure: step 1 took 16.0s, then three 14.1s timeouts, 59.8s in total. Cold model load was not the cause in the observed runs (first cold call 6.2s).
- **`UNSUPPORTED_OUTCOME_CLAIM`** (reproduced 3/3 through the API): `lookup_order` returns `refunded_total: 45.50`, which includes refunds that are only `requested`. The model then says the refund "has already been processed ... credited back to your account". That is not established by any tool result, so the guard was right to refuse it.
- **Fixed (agent.md section 5, 30s wall-clock budget):** each LLM attempt received the whole remaining budget and `LLMService` retried on top, so turns ran 42.7s, 49.0s and 59.8s. The agent now bounds the whole LLM call by the remaining budget and returns `TIME_BUDGET`. This makes turns bounded; it does not make the model faster, and turns that used to succeed after 30s now fall back. The LLM error class is now logged (same lines as open PR #18, which was not on master).
- **Smoke:** build, config, `alembic current` = `a1b2c3d4e5f6 (head)`, seed ("Already seeded."), index generation `dcc1fd3c...`, `/health` 200, `/demo` 200. "I want a refund for order 587": 1 of 3 proposed; the other 2 asked the customer in prose for confirmation or the amount. "Refund of 20.00 for order 587": proposal, no row before confirmation, confirmation created exactly one row (#392 `requested`), replay -> `CONFIRMATION_INVALID` and no second row. Bob's order 590 reads as not found; no token -> 401.
- **Retrieval evaluation (`starter.jsonl`, 21 cases):** recall@1 0.9118, recall@3/5/10 1.0000, MRR 0.9706, nDCG@10 0.9783, 0 failed. The set was written with the corpus, so it is not independent ground truth.
- **Agent evaluation (default settings):** 6/8 on the normal database; `refund-propose` and `refund-no-silent-write` cannot pass there because Alice's latest order is the refunded #588. Freshly seeded scratch database: this branch 6/8 (both failures `TIME_BUDGET`), 8/8, 7/8; unmodified master 7/8, 8/8, 7/8. Results vary between runs; three runs each do not show a difference either way.
- **Tests:** `pytest tests` -> 1338 passed, 14 skipped (4 live Ollama opt-in, 4 root permission checks, 6 Qdrant opt-in). With `RUN_QDRANT_INTEGRATION=1`, `tests/rag/vector_storage`: 284 passed, 5 skipped, 1 failed. `test_qdrant_integration.py` assumes no active alias, and it **removed the live `knowledge_vectors_active` alias** during cleanup; restored with `python -m app.rag.indexing`. Do not run it against an indexed Qdrant.
- **Observed, not fixed:** the claim guard stops at the `.` in an amount, so "The refund amount of $45.50 was processed" passed it (seen when tracing PR #18's code).
- **Owner decisions needed:** (1) how tools report a refund that is only `requested` (`specs/tools/tools.md` section 4); (2) model thinking/latency versus the 30s budget (LLM Service spec / agent D1). Neither was implemented.
- Not run: live Claude API. Nothing merged.

## 2026-12-20 - Post-smoke fixes (owner approved "continue")

- PRs #18, #19, #20 merged (conflicts in `project-state.md`, `agent.py` and a test resolved by keeping both sides).
- `lookup_order` now returns `refunds_pending_amount` (requested + approved) and `refunds_processed_amount` instead of the ambiguous `refunded_total`; `refundable_remaining` still counts both. `specs/tools/tools.md` amended accordingly. The system prompt says a pending refund must not be described as processed.
- Claim guard: decimal amounts, `$` and "credited/refunded" are now recognised.
- New `OLLAMA_THINK` setting (unset keeps model default; `false` disables hidden reasoning). Must be validated with `python -m app.agent.evaluation` on the live model; the earlier observation that thinking-off steps took 1-2s but the model asked "proceed?" instead of proposing is NOT solved by this change.
- `tests/rag/vector_storage/test_qdrant_integration.py` now skips when an active alias exists (it used to repoint and delete the alias).

## 2026-12-20 - Local model switching

- Local-only `GET/POST /v1/dev/model` and `/model` in the terminal chat switch the running assistant between presets (`qwen`, `qwen-fast`, `haiku`, `sonnet`) by rebuilding the workflow from a copy of the settings; production composition is unchanged and the dev routes exist only when APP_ENV=local. Claude presets need ANTHROPIC_API_KEY on the server; the key is never returned. Run guide gained API-key steps and a plain explanation of thinking.

## 2026-12-20 - Demo page model switcher

- `/demo` (APP_ENV=local) now has a model dropdown (same presets as the terminal chat), a "thinking…" indicator, per-reply response time and model label, and highlights the reply after a confirmed refund. PRs #21 and #22 merged.

## 2026-12-20 - One-command local start

- Owner's first local run failed because `.env.example` leaves `DATABASE_URL` and `OLLAMA_URL` empty (alembic/seed: unparsable URL; indexing: empty Ollama base URL). Added `scripts/dev-up.sh` (fills only empty values, generates `AUTH_SECRET`, builds, migrates, seeds, indexes) and Claude Code commands `/start`, `/compare-models`, `/smoke` plus `CLAUDE.md`. The `.env` step is tested; the Docker steps are NOT run here.

## 2026-12-20 - README and status refresh

- README status, architecture diagram, lifecycle, layout, quick start and roadmap brought in line with the implemented system (it still described Phases 4-7 as planned). Added `docs/project-status.md` (done/open tree, known limitations, CV description). Owner reported manual success with qwen-fast: refund confirmation, missing-order handling and refunding an eligible order. Claude models not yet tried by the owner.

## 2026-12-20 - Model comparison tool

- `python -m app.devtools.compare` (APP_ENV=local) runs every available preset through the refund flow (3 proposals, confirm, replay, other-customer question), verifies writes in the database and prints/writes a results table. `/compare-models` now runs it. CI added (PR #26, green incl. domain tests). Claude is billed per token via the Anthropic Console; Gemini was considered as a free alternative but its API/model naming is in flux, so no adapter was built.

## 2026-12-20 - First recorded model comparison

- Owner ran `python -m app.devtools.compare`: qwen3:8b with thinking on, 3/3 proposals, avg 9.4 s, max 17.0 s; thinking off, 3/3 proposals, avg 1.2 s, max 4.3 s. Both: refund created once, replay rejected, no cross-customer leak. Recorded in `docs/model-comparison.md` and the README. Claude models not measured (no key).

## 2026-12-20 - Design decisions document

- Added `docs/design-decisions.md` (decisions, reasons, costs, evidence) linked from the README. Secret scan of tracked files found nothing.

## 2026-12-20 - Refusal wording and interview notes

- Demo run showed the model telling a customer an order was "outside the refund window" when nothing was left to refund. Added a system-prompt rule (give only the reason shown by the tool result or order data) and a prompt test. Not reproduced with the real model; the owner can re-check with the old wording on order 588.
- Added `docs/interview-notes.md` (two lines per design decision, plus honest limits).

## 2026-12-20 - Knowledge upload and indexing UI

- Added local-only `/knowledge` page and `/v1/dev/knowledge*` endpoints (list, put/replace, delete, start indexing, poll job). `build_index` gained an optional progress callback (stage order unchanged, no behaviour change without it). One job at a time, fresh services per run in a worker thread. Documents are written atomically to the knowledge directory (host-mounted in Docker Compose), so uploads show up as untracked files in git.
- Limits: embedding progress is stage-level (one embedding call), job state is in memory (lost on restart), no authentication (APP_ENV=local only). Not yet run against real Ollama/Qdrant; owner verification pending.

## 2026-12-20 - Knowledge UI verified on the real stack

- Ran `/knowledge` in headless Chrome against live PostgreSQL, Qdrant and Ollama (`qwen-fast`): upload, index (new generation built and activated), replace, unchanged re-index (identical index reused) and delete all worked. Answers to "Are gift cards refundable?" followed the uploaded text and cited it, 3/3 each time.
- Fixed, with tests: uploaded files were `root:root` mode `0600` on the host (now `0644`, owned like the knowledge directory); a document changed during an indexing run was reported as up to date. Also: after a restart the page no longer claims documents changed, and it polls every 250 ms because a small run finishes in under a second.
- **Open, not fixed:** once the gift-card document was removed, the model still answered "Gift cards are not refundable", sometimes citing `refund-policy.md`, which does not mention them. It also invented price-matching and payment policies. Three prompt variants (3 runs per question) did not fix it and were not kept. Not tested with a stronger model.
- Ollama-failure path not exercised live (Ollama was not started by this session); it is covered only by the fake-runner unit test.

## 2026-12-20 - Known limitation recorded

- PR #32 merged. Documented in `docs/project-status.md` that policy answers can be invented by the small local model (gift-card test, 3/3) and are not checked against retrieved text.
