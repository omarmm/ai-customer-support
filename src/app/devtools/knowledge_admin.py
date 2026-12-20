"""LOCAL ONLY: manage knowledge documents and run indexing with live progress.

Backs the ``/knowledge`` page. Documents are plain ``.md``/``.txt`` files in the
configured knowledge directory; indexing reuses ``app.rag.indexing.build_index``
unchanged and only observes its progress. One indexing job runs at a time.
"""

from __future__ import annotations

import asyncio
import os
import re
import tempfile
import threading
import time
import uuid
from collections.abc import Callable
from dataclasses import asdict
from pathlib import Path

from app.rag.indexing import STAGES, IndexingError, IndexingReport
from app.rag.ingestion.paths import resolve_source_root

_NAME = re.compile(r"[A-Za-z0-9][A-Za-z0-9 ._-]{0,99}\.(md|txt)\Z")


class InvalidDocument(ValueError):
    """The file name or content is not acceptable."""


class DocumentNotFound(LookupError):
    pass


class JobAlreadyRunning(RuntimeError):
    pass


class KnowledgeAdmin:
    def __init__(self, source_root: Path, max_bytes: int):
        self._root = Path(source_root)
        self._max_bytes = max_bytes

    def _path(self, name: str) -> Path:
        if not isinstance(name, str) or not _NAME.fullmatch(name) or ".." in name:
            raise InvalidDocument("File name must be letters, digits, spaces, '.', '_' or '-' and end in .md or .txt.")
        return self._root / name

    def list(self) -> list[dict]:
        if not self._root.is_dir():
            return []
        items = []
        for entry in sorted(self._root.iterdir(), key=lambda p: p.name.lower()):
            if entry.is_file() and _NAME.fullmatch(entry.name):
                stat = entry.stat()
                items.append({"name": entry.name, "size": stat.st_size, "modified": int(stat.st_mtime)})
        return items

    def save(self, name: str, content: str) -> str:
        """Create or replace a document. Returns ``created`` or ``replaced``."""

        path = self._path(name)
        data = content.encode("utf-8")
        if not content.strip():
            raise InvalidDocument("The document is empty.")
        if len(data) > self._max_bytes:
            raise InvalidDocument(f"The document is larger than {self._max_bytes} bytes.")
        self._root.mkdir(parents=True, exist_ok=True)
        existed = path.exists()
        fd, tmp = tempfile.mkstemp(dir=self._root, prefix=".upload-")
        try:
            with os.fdopen(fd, "wb") as handle:
                handle.write(data)
            self._match_owner(tmp)
            os.replace(tmp, path)
        except BaseException:
            Path(tmp).unlink(missing_ok=True)
            raise
        return "replaced" if existed else "created"

    def _match_owner(self, tmp: str) -> None:
        """Undo mkstemp's private 0600 mode and, where permitted, its owner.

        The container runs as root on a host-mounted directory; without this the
        developer cannot read, edit or commit an uploaded document.
        """

        os.chmod(tmp, 0o644)
        root = self._root.stat()
        try:
            os.chown(tmp, root.st_uid, root.st_gid)
        except OSError:
            pass  # not root, or the filesystem has no ownership

    def delete(self, name: str) -> None:
        path = self._path(name)
        if not path.is_file():
            raise DocumentNotFound(name)
        path.unlink()


IndexRunner = Callable[[Callable[[str, str, int, int], None]], IndexingReport]


def default_index_runner(settings) -> IndexRunner:
    """Build fresh services per run (like the CLI) so nothing is tied to a loop."""

    def run(progress):
        from app.rag.chunking.composition import build_chunking_service
        from app.rag.embeddings.composition import build_embedding_service
        from app.rag.indexing import build_index
        from app.rag.ingestion.service import KnowledgeIngestionService
        from app.rag.vector_storage.composition import build_vector_store

        return asyncio.run(build_index(
            KnowledgeIngestionService.from_settings(settings),
            build_chunking_service(settings),
            build_embedding_service(settings),
            build_vector_store(settings),
            progress,
        ))

    return run


class IndexJobs:
    """Runs one indexing job at a time in a worker thread and exposes its state."""

    def __init__(self, runner: IndexRunner):
        self._runner = runner
        self._lock = threading.Lock()
        self._job: dict | None = None
        self.needs_index = True
        self._changes = 0

    def start(self) -> dict:
        with self._lock:
            if self._job and self._job["state"] == "running":
                raise JobAlreadyRunning("An indexing job is already running.")
            job = {
                "id": uuid.uuid4().hex[:12],
                "state": "running",
                "started_at": time.time(),
                "finished_at": None,
                "stages": [{"name": s, "state": "pending", "done": 0, "total": 0} for s in STAGES],
                "result": None,
                "error": None,
            }
            self._job = job
            changes = self._changes
        threading.Thread(target=self._work, args=(job, changes), daemon=True).start()
        return self.snapshot()

    def _progress(self, job: dict, stage: str, state: str, done: int, total: int) -> None:
        with self._lock:
            for item in job["stages"]:
                if item["name"] == stage:
                    item.update(state=state, done=done, total=total)

    def _work(self, job: dict, changes: int) -> None:
        try:
            report = self._runner(lambda *a: self._progress(job, *a))
            with self._lock:
                job["result"] = asdict(report)
                job["state"] = "done"
                # A document changed during the run may not be in this index.
                self.needs_index = self._changes != changes
        except Exception as exc:  # shown to the local developer; never contains secrets
            message = str(exc) if isinstance(exc, IndexingError) else f"{type(exc).__name__}: {exc}"
            with self._lock:
                for item in job["stages"]:
                    if item["state"] == "running":
                        item["state"] = "failed"
                job["error"] = message[:500]
                job["state"] = "failed"
        finally:
            with self._lock:
                job["finished_at"] = time.time()

    def snapshot(self) -> dict:
        with self._lock:
            job = None if self._job is None else {
                **self._job, "stages": [dict(s) for s in self._job["stages"]]
            }
            return {"needs_index": self.needs_index, "job": job}

    def mark_dirty(self) -> None:
        with self._lock:
            self._changes += 1
            self.needs_index = True


def build_admin(settings) -> KnowledgeAdmin:
    return KnowledgeAdmin(
        resolve_source_root(settings.knowledge_dir), settings.knowledge_max_document_bytes
    )
