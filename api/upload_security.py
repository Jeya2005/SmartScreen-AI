# api\upload_security.py

"""Streaming validation and safe extraction for resume uploads.

This module deliberately writes to generated temporary paths. User supplied
filenames are metadata only and are never used as filesystem destinations.
"""
from __future__ import annotations

import os
import re
import stat
import tempfile
import zipfile
import xml.etree.ElementTree as ET
from pathlib import Path, PurePosixPath
from typing import Any

CHUNK_SIZE = 1024 * 1024
MAX_RESUME_BYTES = 16 * 1024 * 1024
MAX_BATCH_FILES = 50
MAX_BATCH_TOTAL_BYTES = 100 * 1024 * 1024
MAX_ZIP_BYTES = 100 * 1024 * 1024
MAX_ZIP_ENTRIES = 250
MAX_ZIP_MEMBER_BYTES = MAX_RESUME_BYTES
MAX_ZIP_TOTAL_UNCOMPRESSED_BYTES = 100 * 1024 * 1024
MAX_ZIP_COMPRESSION_RATIO = 100.0
MAX_DOCX_ENTRIES = 2_000
MAX_PDF_PAGES = 100
MAX_RENDERED_PDF_PAGE_PIXELS = 80_000_000
MAX_RENDERED_PDF_TOTAL_PIXELS = 200_000_000
MAX_IMAGE_PIXELS = 40_000_000
MAX_DOCX_TOTAL_UNCOMPRESSED_BYTES = 100 * 1024 * 1024

ALLOWED_RESUME_EXTENSIONS = {".pdf", ".docx", ".txt", ".png", ".jpg", ".jpeg"}
ZIP_RESUME_EXTENSIONS = ALLOWED_RESUME_EXTENSIONS


class UploadSecurityError(ValueError):
    """A safe, client-displayable upload validation failure."""

    def __init__(self, detail: str, status_code: int = 400) -> None:
        super().__init__(detail)
        self.detail = detail
        self.status_code = status_code


def safe_display_filename(filename: str | None) -> str:
    """Return a bounded display-only basename; never use it as a disk path."""
    raw = (filename or "resume").replace("\\", "/")
    basename = raw.rsplit("/", 1)[-1]
    basename = "".join(ch for ch in basename if ch.isprintable() and ch not in "/\\")
    basename = basename.strip(" .")[:180]
    if not basename or basename in {".", ".."}:
        return "resume"
    return basename


def _extension(filename: str | None) -> str:
    return Path(safe_display_filename(filename)).suffix.lower()


def _validate_docx(path: str) -> None:
    """Check the DOCX package shape without extracting its members to disk."""
    try:
        with zipfile.ZipFile(path, "r") as archive:
            infos = archive.infolist()
            if not infos or len(infos) > MAX_DOCX_ENTRIES:
                raise UploadSecurityError("DOCX package has an invalid number of members")

            names: set[str] = set()
            total_size = 0
            required = {"[Content_Types].xml", "word/document.xml"}
            found: set[str] = set()
            for info in infos:
                name = info.filename.replace("\\", "/")
                parts = PurePosixPath(name).parts
                if name.startswith("/") or any(part == ".." for part in parts):
                    raise UploadSecurityError("DOCX package contains an unsafe member path")
                if name.casefold() in names:
                    raise UploadSecurityError("DOCX package contains duplicate members")
                names.add(name.casefold())
                if info.flag_bits & 0x1:
                    raise UploadSecurityError("Encrypted DOCX files are not supported")
                mode = (info.external_attr >> 16) & 0xFFFF
                file_type = stat.S_IFMT(mode)
                if file_type not in (0, stat.S_IFREG, stat.S_IFDIR):
                    raise UploadSecurityError("DOCX package contains a special file")
                if info.file_size > MAX_DOCX_TOTAL_UNCOMPRESSED_BYTES:
                    raise UploadSecurityError("DOCX package member is too large")
                total_size += info.file_size
                if total_size > MAX_DOCX_TOTAL_UNCOMPRESSED_BYTES:
                    raise UploadSecurityError("DOCX package expands beyond the allowed size")
                if info.file_size and info.file_size / max(info.compress_size, 1) > MAX_ZIP_COMPRESSION_RATIO:
                    raise UploadSecurityError("DOCX package compression ratio is unsafe")
                if name in required:
                    found.add(name)

            if not required.issubset(found):
                raise UploadSecurityError("File is not a valid DOCX document")

            # Read only the small XML entries needed to establish package validity.
            for name, limit in (("[Content_Types].xml", 1024 * 1024), ("word/document.xml", 10 * 1024 * 1024)):
                with archive.open(name, "r") as member:
                    payload = member.read(limit + 1)
                if len(payload) > limit:
                    raise UploadSecurityError("DOCX XML content exceeds the allowed size")
                try:
                    ET.fromstring(payload)
                except ET.ParseError as exc:
                    raise UploadSecurityError("DOCX document contains malformed XML") from exc
    except UploadSecurityError:
        raise
    except (zipfile.BadZipFile, OSError, KeyError, RuntimeError) as exc:
        raise UploadSecurityError("File is not a valid DOCX document") from exc



def _validate_pdf(path: str) -> None:
    """Reject encrypted, malformed, overlong, or extreme-dimension PDFs."""
    try:
        import fitz

        with fitz.open(path) as document:
            if document.is_encrypted:
                raise UploadSecurityError("Password-protected PDF files are not supported")
            if document.page_count < 1:
                raise UploadSecurityError("PDF does not contain any pages")
            if document.page_count > MAX_PDF_PAGES:
                raise UploadSecurityError(f"PDF exceeds the {MAX_PDF_PAGES}-page limit")
            total_rendered_pixels = 0
            for page in document:
                rect = page.rect
                width_points = float(rect.width)
                height_points = float(rect.height)
                if width_points <= 0 or height_points <= 0:
                    raise UploadSecurityError("PDF contains an invalid page size")
                rendered_pixels = (width_points * 300 / 72) * (height_points * 300 / 72)
                if rendered_pixels > MAX_RENDERED_PDF_PAGE_PIXELS:
                    raise UploadSecurityError("PDF contains a page that is too large to render safely")
                total_rendered_pixels += rendered_pixels
                if total_rendered_pixels > MAX_RENDERED_PDF_TOTAL_PIXELS:
                    raise UploadSecurityError("PDF exceeds the total safe page-rendering budget")
    except UploadSecurityError:
        raise
    except Exception as exc:
        raise UploadSecurityError("Uploaded PDF is malformed or unreadable") from exc


def _validate_image(path: str, expected_format: str) -> None:
    """Verify image structure and cap decoded pixel count against image bombs."""
    try:
        from PIL import Image, UnidentifiedImageError

        with Image.open(path) as image:
            if image.format != expected_format:
                raise UploadSecurityError("Image content does not match the file extension")
            width, height = image.size
            if width <= 0 or height <= 0 or width * height > MAX_IMAGE_PIXELS:
                raise UploadSecurityError("Image dimensions exceed the safe processing limit")
            image.verify()
    except UploadSecurityError:
        raise
    except Exception as exc:
        raise UploadSecurityError("Uploaded image is malformed or unreadable") from exc

def validate_resume_file(path: str, filename: str | None) -> None:
    """Validate the extension and file signature of a staged resume."""
    ext = _extension(filename)
    if ext not in ALLOWED_RESUME_EXTENSIONS:
        raise UploadSecurityError("Unsupported resume file type")

    try:
        with open(path, "rb") as source:
            header = source.read(8192)
    except OSError as exc:
        raise UploadSecurityError("Uploaded file could not be read") from exc

    if not header:
        raise UploadSecurityError("Empty files are not supported")

    if ext == ".pdf":
        if not header.startswith(b"%PDF-"):
            raise UploadSecurityError("File content does not match the PDF extension")
        _validate_pdf(path)
    elif ext == ".docx":
        if not header.startswith(b"PK"):
            raise UploadSecurityError("File content does not match the DOCX extension")
        _validate_docx(path)
    elif ext == ".png":
        if not header.startswith(b"\x89PNG\r\n\x1a\n"):
            raise UploadSecurityError("File content does not match the PNG extension")
        _validate_image(path, "PNG")
    elif ext in {".jpg", ".jpeg"}:
        if not header.startswith(b"\xff\xd8\xff"):
            raise UploadSecurityError("File content does not match the JPEG extension")
        _validate_image(path, "JPEG")
    elif ext == ".txt":
        if b"\x00" in header:
            raise UploadSecurityError("Text resumes must not contain binary data")
        try:
            header.decode("utf-8-sig")
        except UnicodeDecodeError as exc:
            raise UploadSecurityError("Text resumes must use UTF-8 encoding") from exc


async def stream_upload_to_temp(
    upload: Any,
    directory: str,
    *,
    max_bytes: int = MAX_RESUME_BYTES,
    allowed_extensions: set[str] | None = None,
) -> tuple[str, str, int]:
    """Stream an UploadFile into a generated temporary file with a hard cap."""
    display_name = safe_display_filename(getattr(upload, "filename", None))
    ext = Path(display_name).suffix.lower()
    allowed = allowed_extensions or ALLOWED_RESUME_EXTENSIONS
    if ext not in allowed:
        raise UploadSecurityError("Unsupported file type")

    os.makedirs(directory, mode=0o700, exist_ok=True)
    fd, path = tempfile.mkstemp(prefix="smartscreen-", suffix=ext, dir=directory)
    total = 0
    try:
        with os.fdopen(fd, "wb") as destination:
            while True:
                chunk = await upload.read(CHUNK_SIZE)
                if not chunk:
                    break
                total += len(chunk)
                if total > max_bytes:
                    raise UploadSecurityError(
                        f"File exceeds the maximum allowed size ({max_bytes // (1024 * 1024)} MB)",
                        status_code=413,
                    )
                destination.write(chunk)
            destination.flush()
            os.fsync(destination.fileno())

        if total == 0:
            raise UploadSecurityError("Empty files are not supported")

        if allowed is not None and ext in ALLOWED_RESUME_EXTENSIONS:
            validate_resume_file(path, display_name)
        return path, display_name, total
    except Exception:
        try:
            os.remove(path)
        except OSError:
            pass
        raise


def _safe_zip_member_name(raw_name: str) -> str:
    if not raw_name or "\x00" in raw_name:
        raise UploadSecurityError("ZIP archive contains an invalid member name")
    normalized = raw_name.replace("\\", "/")
    if normalized.startswith("/") or normalized.startswith("//") or re.match(r"^[A-Za-z]:", normalized):
        raise UploadSecurityError("ZIP archive contains an absolute member path")
    parts = PurePosixPath(normalized).parts
    if any(part in {"..", ""} for part in parts):
        raise UploadSecurityError("ZIP archive contains a path traversal member")
    return normalized


def extract_safe_zip(zip_path: str, destination: str) -> list[tuple[str, str]]:
    """Validate and stream eligible ZIP members to unique files in destination.

    Returns (temporary_path, safe_original_basename) pairs in archive order.
    Any archive-level security violation rejects the complete archive.
    """
    extracted: list[str] = []
    try:
        if not zipfile.is_zipfile(zip_path):
            raise UploadSecurityError("Uploaded archive is not a valid ZIP file")

        with zipfile.ZipFile(zip_path, "r") as archive:
            infos = archive.infolist()
            if len(infos) > MAX_ZIP_ENTRIES:
                raise UploadSecurityError("ZIP archive contains too many entries")

            seen_paths: set[str] = set()
            seen_candidate_basenames: set[str] = set()
            candidates: list[tuple[zipfile.ZipInfo, str]] = []
            declared_total = 0

            for info in infos:
                normalized = _safe_zip_member_name(info.filename)
                if normalized.casefold() in seen_paths:
                    raise UploadSecurityError("ZIP archive contains duplicate member paths")
                seen_paths.add(normalized.casefold())

                mode = (info.external_attr >> 16) & 0xFFFF
                file_type = stat.S_IFMT(mode)
                if file_type == stat.S_IFLNK or file_type not in (0, stat.S_IFREG, stat.S_IFDIR):
                    raise UploadSecurityError("ZIP archive contains a symbolic link or special file")
                if info.flag_bits & 0x1:
                    raise UploadSecurityError("Encrypted ZIP archives are not supported")
                if info.is_dir():
                    continue

                if info.file_size > MAX_ZIP_MEMBER_BYTES:
                    raise UploadSecurityError("ZIP member exceeds the 16 MB per-file limit", status_code=413)
                declared_total += info.file_size
                if declared_total > MAX_ZIP_TOTAL_UNCOMPRESSED_BYTES:
                    raise UploadSecurityError("ZIP archive expands beyond the 100 MB total limit", status_code=413)
                if info.file_size and info.file_size / max(info.compress_size, 1) > MAX_ZIP_COMPRESSION_RATIO:
                    raise UploadSecurityError("ZIP archive has an unsafe compression ratio")

                ext = Path(normalized).suffix.lower()
                if ext not in ZIP_RESUME_EXTENSIONS:
                    continue
                display_name = safe_display_filename(normalized)
                basename_key = display_name.casefold()
                if basename_key in seen_candidate_basenames:
                    raise UploadSecurityError("ZIP archive contains duplicate resume filenames")
                seen_candidate_basenames.add(basename_key)
                candidates.append((info, display_name))
                if len(candidates) > MAX_BATCH_FILES:
                    raise UploadSecurityError("ZIP archive exceeds the 50-resume limit", status_code=413)

            if not candidates:
                raise UploadSecurityError("No supported resume files were found in the ZIP archive")

            actual_total = 0
            results: list[tuple[str, str]] = []
            for info, display_name in candidates:
                ext = Path(display_name).suffix.lower()
                fd, target = tempfile.mkstemp(prefix="smartscreen-zip-", suffix=ext, dir=destination)
                extracted.append(target)
                member_total = 0
                try:
                    with os.fdopen(fd, "wb") as output, archive.open(info, "r") as source:
                        while True:
                            chunk = source.read(CHUNK_SIZE)
                            if not chunk:
                                break
                            member_total += len(chunk)
                            actual_total += len(chunk)
                            if member_total > MAX_ZIP_MEMBER_BYTES:
                                raise UploadSecurityError("ZIP member exceeded the per-file extraction limit", status_code=413)
                            if actual_total > MAX_ZIP_TOTAL_UNCOMPRESSED_BYTES:
                                raise UploadSecurityError("ZIP archive exceeded the total extraction limit", status_code=413)
                            output.write(chunk)
                    if member_total != info.file_size:
                        raise UploadSecurityError("ZIP member size did not match its directory metadata")
                    validate_resume_file(target, display_name)
                    results.append((target, display_name))
                except Exception:
                    raise
            return results
    except UploadSecurityError:
        for path in extracted:
            try:
                os.remove(path)
            except OSError:
                pass
        raise
    except (zipfile.BadZipFile, RuntimeError, OSError, EOFError) as exc:
        for path in extracted:
            try:
                os.remove(path)
            except OSError:
                pass
        raise UploadSecurityError("ZIP archive is malformed or could not be safely extracted") from exc
