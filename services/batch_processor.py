"""Concurrent batch processor with per-run progress and cooperative cancellation."""
from __future__ import annotations

import inspect
from functools import wraps
import os
import queue
import shutil
import tempfile
import threading
import zipfile
from concurrent.futures import CancelledError, Future, ThreadPoolExecutor, as_completed
from dataclasses import dataclass, field
from datetime import datetime
from pathlib import Path, PurePosixPath, PureWindowsPath
from typing import Any, Callable, Optional


@dataclass
class FileProgress:
    filename: str
    index: int
    total: int
    status: str = "pending"  # pending, processing, completed, error, cancelled
    result: Optional[dict] = None
    error: Optional[str] = None
    start_time: Optional[datetime] = None
    end_time: Optional[datetime] = None


@dataclass
class BatchProgress:
    files: list[FileProgress] = field(default_factory=list)
    completed: int = 0
    failed: int = 0
    start_time: Optional[datetime] = None
    end_time: Optional[datetime] = None
    is_running: bool = False
    is_cancelled: bool = False
    # Every run owns its own queue. It must never be shared across sessions.
    updates: queue.Queue = field(default_factory=queue.Queue, repr=False, compare=False)
    lock: threading.RLock = field(default_factory=threading.RLock, repr=False, compare=False)

    @property
    def total(self) -> int:
        return len(self.files)

    @property
    def progress_pct(self) -> float:
        if self.total == 0:
            return 0.0
        with self.lock:
            finished = sum(file.status in ("completed", "error") for file in self.files)
        return finished / self.total * 100

    @property
    def elapsed_seconds(self) -> float:
        if not self.start_time:
            return 0.0
        return ((self.end_time or datetime.now()) - self.start_time).total_seconds()

    @property
    def eta_seconds(self) -> Optional[float]:
        if self.completed == 0 or self.progress_pct >= 100:
            return None
        elapsed = self.elapsed_seconds
        rate = self.completed / elapsed if elapsed > 0 else 0
        remaining = max(0, self.total - self.completed - self.failed)
        return remaining / rate if rate > 0 else None


def _enqueue_progress_update(progress: BatchProgress, update_type: str, data: dict) -> None:
    progress.updates.put((update_type, data))


def _drain_progress_queue(progress: BatchProgress) -> None:
    """Apply only the updates belonging to this progress object/session."""
    while True:
        try:
            update_type, data = progress.updates.get_nowait()
        except queue.Empty:
            break

        idx = data.get("index", -1)
        if not 0 <= idx < len(progress.files):
            continue
        fp = progress.files[idx]
        with progress.lock:
            if update_type == "file_start":
                fp.status = "processing"
                fp.start_time = data.get("start_time")
            elif update_type == "file_complete":
                if fp.status != "completed":
                    progress.completed += 1
                fp.status = "completed"
                fp.result = data.get("result")
                fp.end_time = data.get("end_time")
            elif update_type in ("file_error", "file_skip"):
                if fp.status != "error":
                    progress.failed += 1
                fp.status = "error"
                fp.error = data.get("error")
                fp.end_time = data.get("end_time")
            elif update_type == "file_cancelled":
                fp.status = "cancelled"
                fp.error = data.get("error", "Processing cancelled")
                fp.end_time = data.get("end_time")


def _accepts_cancellation(function: Callable) -> bool:
    try:
        params = inspect.signature(function).parameters.values()
    except (TypeError, ValueError):
        return False
    return any(
        item.name == "cancellation_event" or item.kind == inspect.Parameter.VAR_KEYWORD
        for item in params
    )


def _serialize_batch_run(method):
    """Prevent reusing one processor object before its previous run has joined."""
    @wraps(method)
    def wrapped(self, *args, **kwargs):
        with self._run_lock:
            return method(self, *args, **kwargs)
    return wrapped


class BatchProcessor:
    """One independent processor per Streamlit session/batch run."""

    def __init__(self, max_workers: int = 4, max_files: int = 50):
        self.max_workers = max(1, min(int(max_workers), 8))
        self.max_files = max(1, int(max_files))
        self._executor: Optional[ThreadPoolExecutor] = None
        self._batch_progress: Optional[BatchProgress] = None
        self._cancel_event = threading.Event()
        self._futures: list[Future] = []
        self._state_lock = threading.RLock()
        self._run_lock = threading.RLock()

    @property
    def progress(self) -> Optional[BatchProgress]:
        return self._batch_progress

    def _new_progress(self, filenames: list[str], *, reset_cancel: bool = True) -> BatchProgress:
        if reset_cancel:
            self._cancel_event = threading.Event()
        self._futures = []
        self._batch_progress = BatchProgress(
            files=[FileProgress(filename=name, index=index, total=len(filenames))
                   for index, name in enumerate(filenames)],
            start_time=datetime.now(),
            is_running=True,
        )
        return self._batch_progress

    def _load_processor(self):
        from services.backend import load_backend
        process_file, _, _, ok = load_backend()
        if not ok or process_file is None:
            raise RuntimeError("Screening backend is not ready")
        return process_file

    def _result_list(self, progress: BatchProgress) -> list[dict]:
        _drain_progress_queue(progress)
        results = []
        for fp in progress.files:
            if fp.result is not None:
                result = dict(fp.result)
                result.setdefault("_filename", fp.filename)
                results.append(result)
            else:
                results.append({
                    "error": fp.error or (
                        "Processing cancelled" if fp.status == "cancelled" else "Unknown processing error"
                    ),
                    "error_code": "cancelled" if fp.status == "cancelled" else "processing_failed",
                    "_filename": fp.filename,
                })
        return results

    def _run_workers(self, progress: BatchProgress, tasks: list[tuple[FileProgress, Any]],
                     jd: str, process_file: Callable, persist_dir: str | None = None) -> list[dict]:
        self._executor = ThreadPoolExecutor(
            max_workers=min(self.max_workers, max(1, len(tasks))),
            thread_name_prefix="smartscreen-batch",
        )
        future_to_fp: dict[Future, FileProgress] = {}
        try:
            for fp, item in tasks:
                if self._cancel_event.is_set():
                    self._mark_cancelled(progress, fp, "Cancelled before processing started")
                    continue
                future = self._executor.submit(
                    self._process_single_file, progress, fp, item, jd, process_file
                )
                future_to_fp[future] = fp
                self._futures.append(future)

            cancellation_applied = False
            for future in as_completed(future_to_fp):
                if self._cancel_event.is_set() and not cancellation_applied:
                    cancellation_applied = True
                    progress.is_cancelled = True
                    for pending, pending_fp in future_to_fp.items():
                        if pending is not future and pending.cancel():
                            self._mark_cancelled(progress, pending_fp, "Cancelled before processing started")
                try:
                    future.result()
                except CancelledError:
                    self._mark_cancelled(progress, future_to_fp[future], "Cancelled before processing started")
                except Exception as exc:
                    fp = future_to_fp[future]
                    self._mark_error(progress, fp, "Resume processing failed")
        finally:
            # Wait for active work to observe the cancellation event before
            # removing the ZIP staging directory or reporting the run finished.
            self._executor.shutdown(wait=True, cancel_futures=self._cancel_event.is_set())
            self._executor = None
            progress.is_running = False
            progress.is_cancelled = self._cancel_event.is_set()
            progress.end_time = datetime.now()
            _drain_progress_queue(progress)
        return self._result_list(progress)

    @_serialize_batch_run
    def process_files(self, uploaded_files: list, jd: str = "") -> list[dict]:
        selected = uploaded_files[:self.max_files]
        progress = self._new_progress([getattr(item, "name", "resume") for item in selected])
        if not selected:
            progress.is_running = False
            progress.end_time = datetime.now()
            return []

        try:
            process_file = self._load_processor()
        except Exception:
            for fp in progress.files:
                self._mark_error(progress, fp, "Screening backend is not ready")
            progress.is_running = False
            progress.end_time = datetime.now()
            _drain_progress_queue(progress)
            return self._result_list(progress)

        return self._run_workers(
            progress,
            list(zip(progress.files, selected)),
            jd,
            process_file,
        )

    @staticmethod
    def _safe_zip_member(member: zipfile.ZipInfo) -> bool:
        name = member.filename.replace("\\", "/")
        posix_path = PurePosixPath(name)
        windows_path = PureWindowsPath(member.filename)
        if posix_path.is_absolute() or windows_path.is_absolute() or windows_path.drive:
            return False
        if any(part in ("..", "") for part in posix_path.parts) or ".." in windows_path.parts:
            return False
        if member.external_attr >> 16 & 0o170000 == 0o120000:
            return False
        if member.flag_bits & 0x1:  # encrypted archive member
            return False
        return True

    @_serialize_batch_run
    def process_zip(self, zip_file, jd: str = "") -> list[dict]:
        """Extract and screen ZIP members while the ZipFile remains open."""
        self._cancel_event = threading.Event()
        self._futures = []
        payload = zip_file.getvalue() if hasattr(zip_file, "getvalue") else zip_file.read()
        persist = tempfile.mkdtemp(prefix="smartscreen-batch-zip-")
        extracted: list[tuple[str, str]] = []
        try:
            archive_path = os.path.join(persist, "upload.zip")
            with open(archive_path, "wb") as handle:
                handle.write(payload)

            try:
                with zipfile.ZipFile(archive_path, "r") as archive:
                    valid_members = []
                    total_expanded = 0
                    for member in archive.infolist():
                        if member.is_dir() or not self._safe_zip_member(member):
                            continue
                        ext = Path(member.filename).suffix.lower()
                        if ext not in (".pdf", ".docx", ".png", ".jpg", ".jpeg", ".txt"):
                            continue
                        if member.file_size > 16 * 1024 * 1024:
                            continue
                        total_expanded += member.file_size
                        if total_expanded > 100 * 1024 * 1024:
                            raise ValueError("ZIP archive exceeds the 100 MB expanded-size limit")
                        valid_members.append(member)
                        if len(valid_members) >= self.max_files:
                            break

                    # Archive object is deliberately kept open for the full
                    # extraction loop; do not access it after this context.
                    for member in valid_members:
                        if self._cancel_event.is_set():
                            break
                        ext = Path(member.filename).suffix.lower()
                        fd, destination = tempfile.mkstemp(
                            prefix="resume-", suffix=ext, dir=persist
                        )
                        try:
                            with os.fdopen(fd, "wb") as output, archive.open(member, "r") as source:
                                remaining = 16 * 1024 * 1024
                                while True:
                                    chunk = source.read(min(1024 * 1024, remaining + 1))
                                    if not chunk:
                                        break
                                    remaining -= len(chunk)
                                    if remaining < 0:
                                        raise ValueError("ZIP member exceeded the 16 MB extraction limit")
                                    output.write(chunk)
                            extracted.append((destination, Path(member.filename).name))
                        except Exception:
                            try:
                                os.remove(destination)
                            except OSError:
                                pass
                            raise
            except zipfile.BadZipFile:
                raise ValueError("Invalid ZIP archive") from None

            progress = self._new_progress([name for _, name in extracted], reset_cancel=False)
            if not extracted:
                progress.is_running = False
                progress.end_time = datetime.now()
                return []

            try:
                process_file = self._load_processor()
            except Exception:
                for fp in progress.files:
                    self._mark_error(progress, fp, "Screening backend is not ready")
                progress.is_running = False
                progress.end_time = datetime.now()
                _drain_progress_queue(progress)
                return self._result_list(progress)

            return self._run_workers(
                progress,
                [(fp, path) for fp, (path, _name) in zip(progress.files, extracted)],
                jd,
                process_file,
                persist_dir=persist,
            )
        except ValueError as exc:
            return [{"error": str(exc), "error_code": "invalid_zip"}]
        finally:
            # _run_workers waits for active workers before returning, so this
            # directory is not removed while inference is still reading files.
            shutil.rmtree(persist, ignore_errors=True)

    def _mark_cancelled(self, progress: BatchProgress, fp: FileProgress, message: str) -> None:
        fp.status = "cancelled"
        fp.error = message
        fp.end_time = datetime.now()
        _enqueue_progress_update(progress, "file_cancelled", {
            "index": fp.index, "error": message, "end_time": fp.end_time,
        })

    def _mark_error(self, progress: BatchProgress, fp: FileProgress, message: str) -> None:
        fp.status = "error"
        fp.error = message
        fp.end_time = datetime.now()
        _enqueue_progress_update(progress, "file_error", {
            "index": fp.index, "error": message, "end_time": fp.end_time,
        })

    def _process_single_file(
        self,
        progress: BatchProgress,
        fp: FileProgress,
        file_path_or_obj: str | Any,
        jd: str,
        process_file: Callable,
    ) -> None:
        from services.backend import save_temp, cleanup_temp

        if self._cancel_event.is_set():
            self._mark_cancelled(progress, fp, "Cancelled before processing started")
            return

        _enqueue_progress_update(progress, "file_start", {
            "index": fp.index,
            "start_time": datetime.now(),
        })
        fp.status = "processing"
        fp.start_time = datetime.now()
        temp_path = None
        path_to_process = file_path_or_obj
        try:
            if not isinstance(file_path_or_obj, str):
                temp_path = save_temp(file_path_or_obj)
                path_to_process = temp_path

            if self._cancel_event.is_set():
                self._mark_cancelled(progress, fp, "Cancelled before inference started")
                return

            if _accepts_cancellation(process_file):
                result = process_file(path_to_process, jd, cancellation_event=self._cancel_event)
            else:
                result = process_file(path_to_process, jd)
            result = dict(result) if isinstance(result, dict) else {"error": "Invalid processing result"}
            result["_filename"] = fp.filename

            if result.get("error_code") == "cancelled" or result.get("error") == "Processing cancelled.":
                self._mark_cancelled(progress, fp, "Processing cancelled")
                return
            if result.get("error"):
                self._mark_error(progress, fp, str(result["error"]))
                return

            fp.result = result
            fp.status = "completed"
            fp.end_time = datetime.now()
            _enqueue_progress_update(progress, "file_complete", {
                "index": fp.index,
                "result": result,
                "end_time": fp.end_time,
            })
        except Exception as exc:
            self._mark_error(progress, fp, "Resume processing failed")
        finally:
            if temp_path:
                cleanup_temp(temp_path)

    def cancel(self) -> None:
        """Signal cancellation to both queued work and the active inference call."""
        self._cancel_event.set()
        progress = self._batch_progress
        if progress is not None:
            progress.is_cancelled = True


def render_batch_progress(progress: BatchProgress) -> None:
    """Render the supplied batch's own progress queue in the Streamlit thread."""
    import streamlit as st

    _drain_progress_queue(progress)
    st.progress(progress.progress_pct / 100, text=f"Progress: {progress.progress_pct:.1f}%")
    if progress.is_running:
        cols = st.columns(4)
        cols[0].metric("Completed", progress.completed)
        cols[1].metric("Failed", progress.failed)
        cols[2].metric("Remaining", max(0, progress.total - progress.completed - progress.failed))
        cols[3].metric("ETA", f"{progress.eta_seconds:.0f}s" if progress.eta_seconds else "—")

    if progress.files:
        with st.expander("File Progress", expanded=progress.is_running):
            for fp in progress.files:
                icon = {
                    "pending": "⏳", "processing": "⚙️", "completed": "✅",
                    "error": "❌", "cancelled": "⏹️",
                }.get(fp.status, "❓")
                cols = st.columns([3, 1, 2, 2])
                cols[0].write(f"{icon} {fp.filename}")
                cols[1].write(fp.status.title())
                if fp.start_time and fp.end_time:
                    cols[2].write(f"{(fp.end_time - fp.start_time).total_seconds():.1f}s")
                elif fp.start_time:
                    cols[2].write("Processing...")
                if fp.error:
                    cols[3].error(fp.error)


def create_batch_processor(max_workers: int = 4, max_files: int = 50) -> BatchProcessor:
    return BatchProcessor(max_workers=max_workers, max_files=max_files)
