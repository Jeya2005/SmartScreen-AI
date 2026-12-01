from __future__ import annotations

import asyncio
import io
import json
import threading
import time
import zipfile
from pathlib import Path

import pytest


def _zip_payload(entries: dict[str, bytes]) -> bytes:
    output = io.BytesIO()
    with zipfile.ZipFile(output, "w", compression=zipfile.ZIP_DEFLATED) as archive:
        for name, payload in entries.items():
            archive.writestr(name, payload)
    return output.getvalue()


def test_process_resume_batch_honours_max_workers_and_preserves_ids(tmp_path, monkeypatch):
    import app.services as services

    active = 0
    peak = 0
    lock = threading.Lock()

    def fake_process(filepath, _jd, *, candidate_id=None, screening_id=None, cancellation_event=None):
        nonlocal active, peak
        with lock:
            active += 1
            peak = max(peak, active)
        try:
            time.sleep(0.04)
            return {
                "filename": Path(filepath).name,
                "candidate_id": candidate_id,
                "screening_id": screening_id,
                "confidence": 50.0,
                "jd_match_score": 0.0,
                "predicted_category": "Test",
            }
        finally:
            with lock:
                active -= 1

    monkeypatch.setattr(services, "process_resume_file", fake_process)
    paths = []
    identities = {}
    for index in range(6):
        path = tmp_path / f"resume-{index}.txt"
        path.write_text("resume", encoding="utf-8")
        paths.append(str(path))
        identities[str(path)] = {
            "candidate_id": f"candidate-{index}",
            "screening_id": f"screening-{index}",
        }

    results = services.process_resume_batch(paths, max_workers=2, identities=identities)

    assert peak == 2
    assert len(results) == 6
    assert {item["candidate_id"] for item in results} == {
        f"candidate-{index}" for index in range(6)
    }
    assert {item["screening_id"] for item in results} == {
        f"screening-{index}" for index in range(6)
    }
    assert all(not Path(path).exists() for path in paths)


def test_process_resume_batch_cancellation_reaches_active_processor(tmp_path, monkeypatch):
    import app.services as services
    from concurrent.futures import ThreadPoolExecutor

    started = threading.Event()
    cancellation = threading.Event()

    def fake_process(filepath, _jd, *, candidate_id=None, screening_id=None, cancellation_event=None):
        started.set()
        assert cancellation_event is cancellation
        while not cancellation_event.is_set():
            time.sleep(0.005)
        return {
            "filename": Path(filepath).name,
            "candidate_id": candidate_id,
            "screening_id": screening_id,
            "error": "Processing cancelled.",
            "error_code": "cancelled",
        }

    monkeypatch.setattr(services, "process_resume_file", fake_process)
    paths = []
    for index in range(3):
        path = tmp_path / f"cancel-{index}.txt"
        path.write_text("resume", encoding="utf-8")
        paths.append(str(path))

    with ThreadPoolExecutor(max_workers=1) as executor:
        future = executor.submit(
            services.process_resume_batch,
            paths,
            "",
            max_workers=1,
            cancellation_event=cancellation,
        )
        assert started.wait(timeout=2)
        cancellation.set()
        results = future.result(timeout=5)

    assert results
    assert all(item["error_code"] == "cancelled" for item in results)
    assert all(not Path(path).exists() for path in paths)


def test_batch_progress_queues_are_isolated():
    from services.batch_processor import BatchProgress, FileProgress, _drain_progress_queue, _enqueue_progress_update

    first = BatchProgress(files=[FileProgress(filename="a.pdf", index=0, total=1)])
    second = BatchProgress(files=[FileProgress(filename="b.pdf", index=0, total=1)])

    _enqueue_progress_update(first, "file_complete", {
        "index": 0,
        "result": {"name": "A"},
        "end_time": None,
    })
    _drain_progress_queue(first)

    assert first.completed == 1
    assert first.files[0].status == "completed"
    assert second.completed == 0
    assert second.files[0].status == "pending"


def test_batch_processor_zip_extracts_while_archive_is_open(monkeypatch):
    import services.backend as backend
    from services.batch_processor import BatchProcessor

    processed = []

    def fake_process(filepath, _jd, cancellation_event=None):
        processed.append(Path(filepath).read_bytes())
        return {"name": "Candidate", "confidence": 90.0}

    monkeypatch.setattr(backend, "load_backend", lambda: (fake_process, None, None, True))
    processor = BatchProcessor(max_workers=2)
    payload = _zip_payload({"folder/one.txt": b"one", "folder/two.txt": b"two"})

    results = processor.process_zip(io.BytesIO(payload))

    assert len(results) == 2
    assert sorted(processed) == [b"one", b"two"]
    assert sorted(item["_filename"] for item in results) == ["one.txt", "two.txt"]
    assert processor.progress is not None
    assert processor.progress.is_running is False


def test_async_backend_zip_uses_shared_inference_pipeline(monkeypatch):
    from services.async_backend import AsyncBackendProcessor

    seen = []

    def fake_process(filepath, _jd, cancellation_event=None):
        seen.append(Path(filepath).read_bytes())
        return {"name": "Candidate", "confidence": 77.0}

    monkeypatch.setattr(AsyncBackendProcessor, "_service_callable", staticmethod(lambda: fake_process))
    processor = AsyncBackendProcessor(max_workers=2)
    payload = _zip_payload({"candidate.txt": b"candidate resume"})

    try:
        results = asyncio.run(processor.process_zip_async(io.BytesIO(payload)))
    finally:
        processor.close()

    assert seen == [b"candidate resume"]
    assert len(results) == 1
    assert results[0]["filename"] == "candidate.txt"
    assert results[0]["name"] == "Candidate"


def test_health_distinguishes_module_loaded_from_model_ready(monkeypatch, tmp_path):
    import api.routes.health as health_route

    for name in health_route.REQUIRED_ARTIFACTS:
        (tmp_path / name).write_bytes(b"present")

    def not_ready():
        return False, "private diagnostic path must not leak"

    monkeypatch.setattr(health_route, "load_backend", lambda: {
        "loaded": True,
        "module_loaded": True,
        "model_ready": False,
        "check_health": not_ready,
    })
    monkeypatch.setattr(health_route, "_resolve_artifacts_dir", lambda: tmp_path)
    monkeypatch.setattr(health_route, "get_device", lambda: "cpu")

    response = asyncio.run(health_route.health_check())

    assert response.module_loaded is True
    assert response.model_ready is False
    assert response.model_loaded is False
    assert response.healthy is False
    assert "private diagnostic" not in response.message


def test_health_probe_exception_never_reports_healthy(monkeypatch, tmp_path):
    import api.routes.health as health_route

    for name in health_route.REQUIRED_ARTIFACTS:
        (tmp_path / name).write_bytes(b"present")

    def broken_probe():
        raise RuntimeError("private filesystem path")

    monkeypatch.setattr(health_route, "load_backend", lambda: {
        "loaded": True,
        "module_loaded": True,
        "model_ready": True,
        "check_health": broken_probe,
    })
    monkeypatch.setattr(health_route, "_resolve_artifacts_dir", lambda: tmp_path)
    monkeypatch.setattr(health_route, "get_device", lambda: "cpu")

    response = asyncio.run(health_route.health_check())

    assert response.module_loaded is True
    assert response.model_ready is False
    assert response.healthy is False
    assert "private filesystem" not in response.message


def test_batch_api_associates_candidates_by_screening_id_after_sort():
    from api.routes.screening import _build_batch_response

    identities = {
        "tmp-a.pdf": {"candidate_id": "candidate-a", "screening_id": "screening-a"},
        "tmp-b.pdf": {"candidate_id": "candidate-b", "screening_id": "screening-b"},
    }
    # Deliberately reverse the input order to simulate a score-sorted batch.
    batch_results = [
        {"filename": "tmp-b.pdf", "candidate_id": "candidate-b", "screening_id": "screening-b", "name": "B", "predicted_category": "Test", "confidence": 99.0},
        {"filename": "tmp-a.pdf", "candidate_id": "candidate-a", "screening_id": "screening-a", "name": "A", "predicted_category": "Test", "confidence": 80.0},
    ]
    response = _build_batch_response(
        batch_results,
        {"tmp-a.pdf": "original-a.pdf", "tmp-b.pdf": "original-b.pdf"},
        None,
        identities,
    )

    by_candidate_id = {item.candidate_id: item for item in response.results}
    assert by_candidate_id["candidate-a"].filename == "original-a.pdf"
    assert by_candidate_id["candidate-b"].filename == "original-b.pdf"
    assert by_candidate_id["candidate-b"].rank == 1


def test_batch_processor_cancel_signals_active_single_file_processor(monkeypatch):
    from concurrent.futures import ThreadPoolExecutor
    import services.backend as backend
    from services.batch_processor import BatchProcessor

    started = threading.Event()
    seen_event = []

    def fake_process(filepath, _jd, cancellation_event=None):
        seen_event.append(cancellation_event)
        started.set()
        while not cancellation_event.is_set():
            time.sleep(0.005)
        return {"error": "Processing cancelled.", "error_code": "cancelled"}

    monkeypatch.setattr(backend, "load_backend", lambda: (fake_process, None, None, True))

    class FakeUpload:
        name = "candidate.txt"
        def read(self):
            return b"candidate resume"

    processor = BatchProcessor(max_workers=1)
    with ThreadPoolExecutor(max_workers=1) as executor:
        future = executor.submit(processor.process_files, [FakeUpload()])
        assert started.wait(timeout=2)
        processor.cancel()
        results = future.result(timeout=5)

    assert seen_event
    assert seen_event[0].is_set()
    assert results[0]["error_code"] == "cancelled"
