"""Async adapter around the canonical synchronous inference service.

This module intentionally contains no second copy of document parsing,
feature extraction, inference or ranking logic. Heavy work is delegated to
app.services.process_resume_file on a bounded executor.
"""
from __future__ import annotations

import asyncio
import io
import os
import shutil
import tempfile
import threading
import zipfile
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass, field
from datetime import datetime
from enum import Enum
from functools import partial, wraps
from pathlib import Path, PurePosixPath, PureWindowsPath
from typing import Any, Callable, Optional

import streamlit as st


class ProcessingStage(Enum):
    PARSE = "parse"
    CLEAN = "clean"
    EXTRACT = "extract"
    EMBED = "embed"
    PREDICT = "predict"
    EXPLAIN = "explain"
    MATCH = "match"
    GAP = "gap"
    LOG = "log"
    COMPLETE = "complete"
    ERROR = "error"


@dataclass
class ProgressUpdate:
    stage: ProcessingStage
    progress: float
    message: str
    details: dict = field(default_factory=dict)
    timestamp: datetime = field(default_factory=datetime.now)


ProgressCallback = Callable[[ProgressUpdate], Any]


def _serialize_async_operation(method):
    @wraps(method)
    async def wrapped(self, *args, **kwargs):
        async with self._operation_lock:
            return await method(self, *args, **kwargs)
    return wrapped


class AsyncBackendProcessor:
    """Non-blocking facade with a worker limit and cooperative cancellation."""

    def __init__(
        self,
        max_workers: int = 4,
        progress_callback: Optional[ProgressCallback] = None,
    ):
        self.max_workers = max(1, min(int(max_workers), 8))
        self.progress_callback = progress_callback
        self._executor = ThreadPoolExecutor(
            max_workers=self.max_workers,
            thread_name_prefix="smartscreen-async",
        )
        self._cancel_event = threading.Event()
        self._operation_lock = asyncio.Lock()
        self._closed = False

    def _emit_progress(self, stage, progress, message, details=None) -> None:
        if not self.progress_callback:
            return
        update = ProgressUpdate(stage=stage, progress=progress, message=message, details=details or {})
        try:
            self.progress_callback(update)
        except Exception:
            # A presentation callback must not fail document processing.
            pass

    async def _run_in_executor(self, func: Callable, *args, **kwargs) -> Any:
        if self._closed:
            raise RuntimeError("Processor has been closed")
        loop = asyncio.get_running_loop()
        future = loop.run_in_executor(self._executor, partial(func, *args, **kwargs))
        try:
            return await asyncio.shield(future)
        except asyncio.CancelledError:
            self._cancel_event.set()
            # A worker thread cannot be force-stopped. Join it before callers
            # remove its temporary files or tear down the staging directory.
            result = None
            try:
                result = await asyncio.shield(future)
            except Exception:
                pass
            if func == self._save_temp_sync and isinstance(result, str):
                await loop.run_in_executor(self._executor, self._cleanup_temp_sync, result)
            raise

    def cancel(self) -> None:
        """Signal the active inference call; it stops at the next safe boundary."""
        self._cancel_event.set()

    @staticmethod
    def _save_temp_sync(uploaded_file) -> str:
        suffix = Path(getattr(uploaded_file, "name", None) or getattr(uploaded_file, "filename", "resume.bin")).suffix
        with tempfile.NamedTemporaryFile(delete=False, suffix=suffix or ".bin", prefix="smartscreen-") as handle:
            if hasattr(uploaded_file, "getvalue"):
                payload = uploaded_file.getvalue()
            else:
                payload = uploaded_file.read()
            handle.write(payload)
            return handle.name

    @staticmethod
    def _cleanup_temp_sync(filepath: str) -> None:
        try:
            if filepath and os.path.exists(filepath):
                os.remove(filepath)
        except OSError:
            pass

    @staticmethod
    def _service_callable():
        from app.services import process_resume_file
        return process_resume_file

    def _invoke_shared_pipeline(self, filepath: str, jd: str, cancellation_event):
        # Resolve/import the heavyweight processing module on a worker thread,
        # not while executing the async request on the event loop.
        process_file = self._service_callable()
        return process_file(filepath, jd, cancellation_event=cancellation_event)

    async def _process_path(self, filepath: str, filename: str, jd: str, cancellation_event) -> dict:
        if cancellation_event.is_set():
            return {"filename": filename, "error": "Processing cancelled.", "error_code": "cancelled"}
        self._emit_progress(ProcessingStage.PARSE, 5, f"Processing {filename}")
        result = await self._run_in_executor(
            self._invoke_shared_pipeline,
            filepath,
            jd,
            cancellation_event,
        )
        result = dict(result) if isinstance(result, dict) else {"error": "Invalid processing result"}
        result["filename"] = filename
        self._emit_progress(
            ProcessingStage.ERROR if result.get("error") else ProcessingStage.COMPLETE,
            0 if result.get("error") else 100,
            f"Processing failed for {filename}" if result.get("error") else f"Completed {filename}",
        )
        return result

    async def _process_paths(self, paths: list[tuple[str, str]], jd: str, cancellation_event) -> list[dict]:
        async def run_one(index: int, path: str, filename: str):
            return index, await self._process_path(path, filename, jd, cancellation_event)

        tasks = [
            asyncio.create_task(run_one(index, path, name))
            for index, (path, name) in enumerate(paths)
        ]
        results_by_index: dict[int, dict] = {}
        try:
            for completed in asyncio.as_completed(tasks):
                index, result = await completed
                results_by_index[index] = result
        except asyncio.CancelledError:
            cancellation_event.set()
            # Do not tear down staging files while their worker threads still read them.
            await asyncio.gather(*tasks, return_exceptions=True)
            raise
        return [results_by_index[index] for index in sorted(results_by_index)]


    @_serialize_async_operation
    async def process_single_async(self, uploaded_file, job_description: str = "") -> dict:
        self._cancel_event = threading.Event()
        cancellation_event = self._cancel_event
        tmp_path = await self._run_in_executor(self._save_temp_sync, uploaded_file)
        filename = getattr(uploaded_file, "name", None) or getattr(uploaded_file, "filename", Path(tmp_path).name)
        try:
            return await self._process_path(tmp_path, filename, job_description, cancellation_event)
        finally:
            await self._run_in_executor(self._cleanup_temp_sync, tmp_path)

    @_serialize_async_operation
    async def process_batch_async(
        self,
        uploaded_files: list,
        job_description: str = "",
        max_files: int = 50,
    ) -> list[dict]:
        self._cancel_event = threading.Event()
        cancellation_event = self._cancel_event
        selected = uploaded_files[:max_files]
        staged: list[tuple[str, str]] = []
        try:
            for upload in selected:
                if cancellation_event.is_set():
                    break
                path = await self._run_in_executor(self._save_temp_sync, upload)
                name = getattr(upload, "name", None) or getattr(upload, "filename", Path(path).name)
                staged.append((path, name))
            return await self._process_paths(staged, job_description, cancellation_event)
        finally:
            # _process_paths waits for active inference calls before returning.
            for path, _name in staged:
                await self._run_in_executor(self._cleanup_temp_sync, path)

    @staticmethod
    def _extract_zip_sync(payload: bytes, persist: str, max_files: int) -> list[tuple[str, str]]:
        extracted: list[tuple[str, str]] = []
        total_expanded = 0
        try:
            with zipfile.ZipFile(io.BytesIO(payload), "r") as archive:
                members = []
                for member in archive.infolist():
                    if member.is_dir():
                        continue
                    normalized = member.filename.replace("\\", "/")
                    posix_path = PurePosixPath(normalized)
                    windows_path = PureWindowsPath(member.filename)
                    if posix_path.is_absolute() or windows_path.is_absolute() or windows_path.drive:
                        continue
                    if any(part in ("..", "") for part in posix_path.parts) or ".." in windows_path.parts:
                        continue
                    if member.external_attr >> 16 & 0o170000 == 0o120000 or member.flag_bits & 0x1:
                        continue
                    ext = Path(member.filename).suffix.lower()
                    if ext not in (".pdf", ".docx", ".png", ".jpg", ".jpeg", ".txt"):
                        continue
                    if member.file_size > 16 * 1024 * 1024:
                        continue
                    total_expanded += member.file_size
                    if total_expanded > 100 * 1024 * 1024:
                        raise ValueError("ZIP archive exceeds the 100 MB expanded-size limit")
                    members.append(member)
                    if len(members) >= max_files:
                        break

                # The ZipFile stays open for this complete extraction loop.
                for member in members:
                    ext = Path(member.filename).suffix.lower()
                    fd, destination = tempfile.mkstemp(prefix="resume-", suffix=ext, dir=persist)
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
        return extracted

    @_serialize_async_operation
    async def process_zip_async(
        self,
        zip_file,
        job_description: str = "",
        max_files: int = 50,
    ) -> list[dict]:
        self._cancel_event = threading.Event()
        cancellation_event = self._cancel_event
        payload = zip_file.getvalue() if hasattr(zip_file, "getvalue") else zip_file.read()
        persist = tempfile.mkdtemp(prefix="smartscreen-async-zip-")
        extracted: list[tuple[str, str]] = []
        self._emit_progress(ProcessingStage.PARSE, 5, "Extracting ZIP archive")
        try:
            extracted = await self._run_in_executor(
                self._extract_zip_sync, payload, persist, max_files
            )
            if cancellation_event.is_set():
                return []
            return await self._process_paths(extracted, job_description, cancellation_event)
        finally:
            # _process_paths has joined all active worker calls before cleanup.
            shutil.rmtree(persist, ignore_errors=True)

    def close(self) -> None:
        if not self._closed:
            self._closed = True
            self._cancel_event.set()
            self._executor.shutdown(wait=True, cancel_futures=True)


# ─── Streamlit Integration ─────────────────────────────────────────────────────
def create_async_processor(max_workers: int = 4) -> AsyncBackendProcessor:
    progress_container = st.container()
    stage_container = st.container()

    def progress_callback(update: ProgressUpdate) -> None:
        with progress_container:
            st.progress(update.progress / 100, text=f"{update.message} ({update.progress:.0f}%)")
        with stage_container:
            if update.stage != ProcessingStage.COMPLETE:
                st.caption(f"Processing: {update.message}")

    return AsyncBackendProcessor(max_workers=max_workers, progress_callback=progress_callback)


class ModelReloader:
    """Handle model hot-reloading without blocking the async caller."""

    def __init__(self):
        self._reload_lock = asyncio.Lock()
        self._last_reload = None

    async def reload_model(self, progress_callback: Optional[ProgressCallback] = None) -> tuple[bool, str]:
        async with self._reload_lock:
            try:
                def emit(stage: ProcessingStage, progress: float, message: str):
                    if progress_callback:
                        progress_callback(ProgressUpdate(stage=stage, progress=progress, message=message))

                emit(ProcessingStage.PARSE, 10, "Preparing model reload")
                from services.backend import reload_backend
                loop = asyncio.get_running_loop()
                ok = await loop.run_in_executor(None, reload_backend)
                if not ok:
                    emit(ProcessingStage.ERROR, 0, "Model reload failed")
                    return False, "Model reload failed - model is not ready"
                self._last_reload = datetime.now()
                emit(ProcessingStage.COMPLETE, 100, "Model reloaded")
                return True, "Model reloaded successfully"
            except Exception as exc:
                if progress_callback:
                    progress_callback(ProgressUpdate(
                        stage=ProcessingStage.ERROR,
                        progress=0,
                        message=f"Model reload failed ({type(exc).__name__})",
                    ))
                return False, "Model reload failed; inspect server logs"


_model_reloader: Optional[ModelReloader] = None


def get_model_reloader() -> ModelReloader:
    global _model_reloader
    if _model_reloader is None:
        _model_reloader = ModelReloader()
    return _model_reloader


async def reload_model_with_progress(
    progress_callback: Optional[ProgressCallback] = None,
) -> tuple[bool, str]:
    return await get_model_reloader().reload_model(progress_callback)
