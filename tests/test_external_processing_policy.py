from pathlib import Path

import nlp.nemotron_parse as parser


def test_external_nemotron_processing_is_disabled_without_explicit_opt_in(tmp_path: Path, monkeypatch):
    pdf_path = tmp_path / "resume.pdf"
    pdf_path.write_bytes(b"%PDF-1.7\n")
    expected = parser.NemotronParseResult(pages=[], parser_used="fallback")

    monkeypatch.setattr(parser, "NEMOTRON_PARSE_ENABLED", False)
    monkeypatch.setattr(parser, "NVIDIA_API_KEY", "test-key")
    monkeypatch.setattr(parser, "_parse_with_nemotron", lambda _path: (_ for _ in ()).throw(AssertionError("external API must not be called")))
    monkeypatch.setattr(parser, "_parse_with_local_fallback", lambda _path: expected)

    result = parser.parse_document(str(pdf_path), use_nemotron=True)
    assert result is expected


def test_call_site_can_explicitly_choose_local_processing(tmp_path: Path, monkeypatch):
    pdf_path = tmp_path / "resume.pdf"
    pdf_path.write_bytes(b"%PDF-1.7\n")
    expected = parser.NemotronParseResult(pages=[], parser_used="fallback")

    monkeypatch.setattr(parser, "NEMOTRON_PARSE_ENABLED", True)
    monkeypatch.setattr(parser, "NVIDIA_API_KEY", "test-key")
    monkeypatch.setattr(parser, "_parse_with_nemotron", lambda _path: (_ for _ in ()).throw(AssertionError("external API must not be called")))
    monkeypatch.setattr(parser, "_parse_with_local_fallback", lambda _path: expected)

    result = parser.parse_document(str(pdf_path), use_nemotron=False)
    assert result is expected
