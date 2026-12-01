from __future__ import annotations

import asyncio
import io
import os
import stat
import zipfile
from pathlib import Path

import pytest

from api.upload_security import (
    UploadSecurityError,
    extract_safe_zip,
    stream_upload_to_temp,
    validate_resume_file,
)


class FakeUpload:
    def __init__(self, filename: str, payload: bytes):
        self.filename = filename
        self._stream = io.BytesIO(payload)

    async def read(self, size: int = -1) -> bytes:
        return self._stream.read(size)


def make_pdf(page_count: int = 1) -> bytes:
    import fitz

    document = fitz.open()
    for index in range(page_count):
        page = document.new_page()
        page.insert_text((72, 72), f"Synthetic resume fixture {index + 1}")
    payload = document.tobytes()
    document.close()
    return payload


MINIMAL_PDF = make_pdf()


def make_docx() -> bytes:
    buffer = io.BytesIO()
    with zipfile.ZipFile(buffer, "w", compression=zipfile.ZIP_DEFLATED) as archive:
        archive.writestr(
            "[Content_Types].xml",
            '<?xml version="1.0"?><Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types"/>',
        )
        archive.writestr(
            "word/document.xml",
            '<?xml version="1.0"?><w:document xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main"><w:body/></w:document>',
        )
    return buffer.getvalue()


def write_zip(path: Path, members: list[tuple[str, bytes]]) -> None:
    with zipfile.ZipFile(path, "w", compression=zipfile.ZIP_DEFLATED) as archive:
        for name, payload in members:
            archive.writestr(name, payload)


def test_streaming_upload_stages_file_with_generated_name(tmp_path: Path):
    staged, display_name, size = asyncio.run(
        stream_upload_to_temp(FakeUpload("folder\\candidate.pdf", MINIMAL_PDF), str(tmp_path))
    )

    assert Path(staged).parent == tmp_path
    assert Path(staged).name != "candidate.pdf"
    assert display_name == "candidate.pdf"
    assert size == len(MINIMAL_PDF)
    assert Path(staged).read_bytes() == MINIMAL_PDF


def test_streaming_upload_rejects_size_over_limit_and_removes_partial_file(tmp_path: Path):
    with pytest.raises(UploadSecurityError) as exc:
        asyncio.run(
            stream_upload_to_temp(
                FakeUpload("large.pdf", MINIMAL_PDF + b"x" * 100),
                str(tmp_path),
                max_bytes=20,
            )
        )

    assert exc.value.status_code == 413
    assert list(tmp_path.iterdir()) == []


def test_streaming_upload_rejects_extension_signature_mismatch(tmp_path: Path):
    with pytest.raises(UploadSecurityError, match="does not match"):
        asyncio.run(stream_upload_to_temp(FakeUpload("fake.pdf", b"not a PDF"), str(tmp_path)))
    assert list(tmp_path.iterdir()) == []


def test_valid_docx_package_is_accepted(tmp_path: Path):
    docx_path = tmp_path / "valid.docx"
    docx_path.write_bytes(make_docx())
    validate_resume_file(str(docx_path), "valid.docx")


def test_docx_with_missing_required_parts_is_rejected(tmp_path: Path):
    docx_path = tmp_path / "invalid.docx"
    with zipfile.ZipFile(docx_path, "w") as archive:
        archive.writestr("word/styles.xml", "<styles/>")
    with pytest.raises(UploadSecurityError, match="valid DOCX"):
        validate_resume_file(str(docx_path), "invalid.docx")


def test_valid_zip_extracts_to_unique_temp_paths(tmp_path: Path):
    archive_path = tmp_path / "resumes.zip"
    write_zip(archive_path, [("folder/Alice.pdf", MINIMAL_PDF), ("folder/Bob.pdf", MINIMAL_PDF)])

    extracted = extract_safe_zip(str(archive_path), str(tmp_path))
    assert len(extracted) == 2
    assert extracted[0][0] != extracted[1][0]
    assert [name for _, name in extracted] == ["Alice.pdf", "Bob.pdf"]
    assert all(Path(path).read_bytes() == MINIMAL_PDF for path, _ in extracted)


def test_zip_path_traversal_is_rejected(tmp_path: Path):
    archive_path = tmp_path / "traversal.zip"
    write_zip(archive_path, [("../escape.pdf", MINIMAL_PDF)])

    with pytest.raises(UploadSecurityError, match="path traversal"):
        extract_safe_zip(str(archive_path), str(tmp_path))


def test_zip_windows_absolute_path_is_rejected(tmp_path: Path):
    archive_path = tmp_path / "absolute.zip"
    write_zip(archive_path, [("C:\\temp\\escape.pdf", MINIMAL_PDF)])

    with pytest.raises(UploadSecurityError, match="absolute"):
        extract_safe_zip(str(archive_path), str(tmp_path))


def test_zip_duplicate_basenames_are_rejected(tmp_path: Path):
    archive_path = tmp_path / "duplicate.zip"
    write_zip(archive_path, [("one/resume.pdf", MINIMAL_PDF), ("two/RESUME.PDF", MINIMAL_PDF)])

    with pytest.raises(UploadSecurityError, match="duplicate resume filenames"):
        extract_safe_zip(str(archive_path), str(tmp_path))


def test_zip_symlink_entry_is_rejected(tmp_path: Path):
    archive_path = tmp_path / "symlink.zip"
    info = zipfile.ZipInfo("link.pdf")
    info.create_system = 3
    info.external_attr = (stat.S_IFLNK | 0o777) << 16
    with zipfile.ZipFile(archive_path, "w") as archive:
        archive.writestr(info, "target.pdf")

    with pytest.raises(UploadSecurityError, match="symbolic link"):
        extract_safe_zip(str(archive_path), str(tmp_path))


def test_zip_high_compression_ratio_is_rejected(tmp_path: Path):
    archive_path = tmp_path / "bomb.zip"
    write_zip(archive_path, [("compressed.txt", b"A" * 100_000)])

    with pytest.raises(UploadSecurityError, match="compression ratio"):
        extract_safe_zip(str(archive_path), str(tmp_path))


def test_non_zip_payload_is_rejected(tmp_path: Path):
    archive_path = tmp_path / "not-a-zip.zip"
    archive_path.write_bytes(b"not zip content")

    with pytest.raises(UploadSecurityError, match="valid ZIP"):
        extract_safe_zip(str(archive_path), str(tmp_path))


def test_zip_entry_count_limit_is_enforced(tmp_path: Path, monkeypatch):
    import api.upload_security as security

    archive_path = tmp_path / "too-many-entries.zip"
    write_zip(archive_path, [("one.pdf", MINIMAL_PDF), ("two.pdf", MINIMAL_PDF)])
    monkeypatch.setattr(security, "MAX_ZIP_ENTRIES", 1)

    with pytest.raises(UploadSecurityError, match="too many entries"):
        extract_safe_zip(str(archive_path), str(tmp_path))


def test_zip_member_size_limit_is_enforced_from_metadata(tmp_path: Path, monkeypatch):
    import api.upload_security as security

    archive_path = tmp_path / "large-member.zip"
    write_zip(archive_path, [("large.pdf", MINIMAL_PDF)])
    monkeypatch.setattr(security, "MAX_ZIP_MEMBER_BYTES", 8)

    with pytest.raises(UploadSecurityError, match="per-file limit"):
        extract_safe_zip(str(archive_path), str(tmp_path))


def test_zip_aggregate_expanded_size_limit_is_enforced(tmp_path: Path, monkeypatch):
    import api.upload_security as security

    archive_path = tmp_path / "large-total.zip"
    write_zip(archive_path, [("one.pdf", MINIMAL_PDF), ("two.pdf", MINIMAL_PDF)])
    monkeypatch.setattr(security, "MAX_ZIP_TOTAL_UNCOMPRESSED_BYTES", len(MINIMAL_PDF) + 1)

    with pytest.raises(UploadSecurityError, match="total limit"):
        extract_safe_zip(str(archive_path), str(tmp_path))


def test_pdf_page_limit_is_enforced(tmp_path: Path, monkeypatch):
    import api.upload_security as security

    pdf_path = tmp_path / "many-pages.pdf"
    pdf_path.write_bytes(make_pdf(page_count=2))
    monkeypatch.setattr(security, "MAX_PDF_PAGES", 1)

    with pytest.raises(UploadSecurityError, match="page limit"):
        validate_resume_file(str(pdf_path), "many-pages.pdf")


def test_image_pixel_limit_is_enforced(tmp_path: Path, monkeypatch):
    from PIL import Image
    import api.upload_security as security

    image_path = tmp_path / "large.png"
    Image.new("RGB", (4, 4), color="white").save(image_path, format="PNG")
    monkeypatch.setattr(security, "MAX_IMAGE_PIXELS", 15)

    with pytest.raises(UploadSecurityError, match="dimensions"):
        validate_resume_file(str(image_path), "large.png")


def test_valid_png_is_accepted(tmp_path: Path):
    from PIL import Image

    image_path = tmp_path / "valid.png"
    Image.new("RGB", (2, 2), color="white").save(image_path, format="PNG")
    validate_resume_file(str(image_path), "valid.png")


def test_pdf_total_rendering_budget_is_enforced(tmp_path: Path, monkeypatch):
    import api.upload_security as security

    pdf_path = tmp_path / "large-render-budget.pdf"
    pdf_path.write_bytes(make_pdf(page_count=2))
    monkeypatch.setattr(security, "MAX_RENDERED_PDF_TOTAL_PIXELS", 1)

    with pytest.raises(UploadSecurityError, match="total safe page-rendering budget"):
        validate_resume_file(str(pdf_path), "large-render-budget.pdf")
