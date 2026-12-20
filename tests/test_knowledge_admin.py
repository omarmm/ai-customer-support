import os
import threading
from types import SimpleNamespace

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

from app.api.support import dev_router
from app.core.config import get_settings
from app.devtools.knowledge_admin import (
    DocumentNotFound, IndexJobs, InvalidDocument, JobAlreadyRunning, KnowledgeAdmin,
)
from app.rag.indexing import IndexingError, IndexingReport


def report():
    return IndexingReport("g" * 64, "e" * 64, 2, 5, True, True, None)


def test_save_replace_list_delete(tmp_path):
    admin = KnowledgeAdmin(tmp_path, 1000)

    assert admin.save("Refunds.md", "# Refunds\nText") == "created"
    assert admin.save("Refunds.md", "# Refunds\nNew text") == "replaced"
    assert [d["name"] for d in admin.list()] == ["Refunds.md"]
    assert (tmp_path / "Refunds.md").read_text() == "# Refunds\nNew text"
    assert not [p for p in tmp_path.iterdir() if p.name.startswith(".upload-")]
    admin.delete("Refunds.md")
    assert admin.list() == []
    with pytest.raises(DocumentNotFound):
        admin.delete("Refunds.md")


def test_saved_files_are_readable_and_owned_like_the_directory(tmp_path):
    if os.geteuid() == 0:
        os.chown(tmp_path, 1234, 1234)
    admin = KnowledgeAdmin(tmp_path, 1000)

    for _ in ("created", "replaced"):
        admin.save("a.md", "text")
        saved, root = (tmp_path / "a.md").stat(), tmp_path.stat()
        assert saved.st_mode & 0o777 == 0o644
        assert saved.st_uid == root.st_uid


@pytest.mark.parametrize("name", ["../x.md", "a/b.md", "x.exe", ".md", "a" * 120 + ".md", "x.md\n", "..md", ""])
def test_rejects_unsafe_names(tmp_path, name):
    with pytest.raises(InvalidDocument):
        KnowledgeAdmin(tmp_path, 1000).save(name, "text")


def test_rejects_empty_and_oversized(tmp_path):
    admin = KnowledgeAdmin(tmp_path, 10)
    with pytest.raises(InvalidDocument):
        admin.save("a.md", "   ")
    with pytest.raises(InvalidDocument):
        admin.save("a.md", "x" * 11)


def wait(jobs):
    for _ in range(200):
        snap = jobs.snapshot()
        if snap["job"]["state"] != "running":
            return snap
        threading.Event().wait(0.01)
    raise AssertionError("job did not finish")


def test_job_success_tracks_stages_and_clears_dirty():
    def runner(progress):
        progress("ingest", "running", 0, 0)
        progress("ingest", "done", 2, 2)
        return report()

    jobs = IndexJobs(runner)
    assert jobs.snapshot()["needs_index"] is True
    jobs.start()
    snap = wait(jobs)

    assert snap["job"]["state"] == "done" and snap["needs_index"] is False
    assert snap["job"]["stages"][0] == {"name": "ingest", "state": "done", "done": 2, "total": 2}
    assert snap["job"]["result"]["chunks"] == 5
    jobs.mark_dirty()
    assert jobs.snapshot()["needs_index"] is True


def test_job_failure_marks_running_stage_failed_and_keeps_dirty():
    def runner(progress):
        progress("embed", "running", 0, 5)
        raise IndexingError("embedding service unavailable")

    jobs = IndexJobs(runner)
    jobs.start()
    snap = wait(jobs)

    stages = {s["name"]: s["state"] for s in snap["job"]["stages"]}
    assert snap["job"]["state"] == "failed" and stages["embed"] == "failed"
    assert "embedding service unavailable" in snap["job"]["error"]
    assert snap["needs_index"] is True


def test_change_during_a_run_keeps_needs_index():
    gate = threading.Event()
    jobs = IndexJobs(lambda progress: gate.wait(5) and report())
    jobs.start()
    jobs.mark_dirty()
    gate.set()

    assert wait(jobs)["needs_index"] is True
    jobs.start()
    assert wait(jobs)["needs_index"] is False


def test_only_one_job_at_a_time():
    gate = threading.Event()
    jobs = IndexJobs(lambda progress: gate.wait(5) and report())
    jobs.start()
    with pytest.raises(JobAlreadyRunning):
        jobs.start()
    gate.set()
    wait(jobs)


def make_client(tmp_path, runner=None):
    app = FastAPI()
    app.state.settings = get_settings()
    app.state.knowledge_admin = KnowledgeAdmin(tmp_path, 1000)
    app.state.index_jobs = IndexJobs(runner or (lambda progress: report()))
    app.include_router(dev_router)
    return TestClient(app)


def test_api_upload_list_index_delete(tmp_path):
    client = make_client(tmp_path)

    put = client.put("/v1/dev/knowledge/documents", json={"filename": "faq.md", "content": "# FAQ\nHello"})
    assert put.status_code == 200 and put.json()["outcome"] == "created"
    again = client.put("/v1/dev/knowledge/documents", json={"filename": "faq.md", "content": "# FAQ\nHi"})
    assert again.json()["outcome"] == "replaced"
    listing = client.get("/v1/dev/knowledge").json()
    assert [d["name"] for d in listing["documents"]] == ["faq.md"] and listing["needs_index"] is True

    assert client.post("/v1/dev/knowledge/index").status_code == 202
    wait(client.app.state.index_jobs)
    assert client.get("/v1/dev/knowledge").json()["job"]["state"] == "done"

    assert client.delete("/v1/dev/knowledge/documents/faq.md").status_code == 200
    assert client.get("/v1/dev/knowledge").json()["needs_index"] is True
    assert client.delete("/v1/dev/knowledge/documents/faq.md").status_code == 404


def test_api_rejects_bad_input_and_page_is_served(tmp_path):
    client = make_client(tmp_path)

    assert client.put("/v1/dev/knowledge/documents", json={"filename": "../x.md", "content": "a"}).status_code == 422
    assert client.put("/v1/dev/knowledge/documents", json={"filename": "x.exe", "content": "a"}).status_code == 422
    assert client.delete("/v1/dev/knowledge/documents/..%2Fx.md").status_code in (404, 422)
    page = client.get("/knowledge")
    assert page.status_code == 200 and "Index now" in page.text and "textContent" in page.text
    assert not [p for p in tmp_path.iterdir()]


def test_api_unavailable_without_state():
    app = FastAPI()
    app.state.settings = get_settings()
    app.include_router(dev_router)
    assert TestClient(app).get("/v1/dev/knowledge").status_code == 503
