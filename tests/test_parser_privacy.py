from __future__ import annotations

import logging


def test_pdf_parser_does_not_return_or_log_candidate_path(tmp_path, monkeypatch, caplog):
    import scripts.parse_pdf as parser

    resume_path = tmp_path / "private-candidate-name.pdf"
    resume_path.write_bytes(b"%PDF-test")

    def fail_open(_path):
        raise RuntimeError(f"parser failed at {resume_path} with private resume text")

    monkeypatch.setattr(parser.fitz, "open", fail_open)
    with caplog.at_level(logging.ERROR):
        result = parser.extract_text_from_pdf(str(resume_path))

    assert result == "Error: PDF could not be processed."
    assert str(resume_path) not in result
    assert str(resume_path) not in caplog.text
    assert "private resume text" not in caplog.text


def test_docx_parser_does_not_return_or_log_candidate_path(tmp_path, monkeypatch, caplog):
    import scripts.parse_docx as parser

    resume_path = tmp_path / "private-candidate-name.docx"
    resume_path.write_bytes(b"PK-test")

    def fail_document(_path):
        raise RuntimeError(f"cannot parse {resume_path}; candidate email: private@example.test")

    monkeypatch.setattr(parser.docx, "Document", fail_document)
    with caplog.at_level(logging.ERROR):
        result = parser.extract_text_from_docx(str(resume_path))

    assert result == "Error: DOCX could not be processed."
    assert str(resume_path) not in result
    assert str(resume_path) not in caplog.text
    assert "private@example.test" not in caplog.text


def test_ocr_parser_does_not_log_image_path_on_validation_failure(tmp_path, monkeypatch, caplog):
    import scripts.ocr_image as parser

    image_path = tmp_path / "private-candidate-photo.png"
    image_path.write_bytes(b"not an image")

    def fail_image_open(_path):
        raise OSError(f"invalid image at {image_path}: private pixels")

    monkeypatch.setattr(parser.Image, "open", fail_image_open)
    with caplog.at_level(logging.WARNING):
        result = parser.extract_text_from_image(str(image_path), tesseract_cmd="tesseract")

    assert result == "Error: Image is malformed or unreadable."
    assert str(image_path) not in result
    assert str(image_path) not in caplog.text
    assert "private pixels" not in caplog.text


def test_ocr_pixel_limit_rejects_large_image_before_preprocessing(tmp_path, monkeypatch):
    import scripts.ocr_image as parser

    image_path = tmp_path / "large.png"
    image_path.write_bytes(b"fixture")

    class FakeImage:
        size = (10_000, 10_000)
        def __enter__(self): return self
        def __exit__(self, *_args): return False
        def verify(self): raise AssertionError("verify must not run after pixel-limit rejection")

    monkeypatch.setattr(parser.Image, "open", lambda _path: FakeImage())
    result = parser.extract_text_from_image(str(image_path), tesseract_cmd="tesseract")
    assert result == "Error: Image dimensions exceed the safe OCR processing limit."
