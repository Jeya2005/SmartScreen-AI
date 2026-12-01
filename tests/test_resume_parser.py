# tests/test_resume_parser.py
import os
import tempfile
import pytest
from scripts.clean_text import clean_resume_text
from scripts.parse_pdf  import extract_text_from_pdf
from scripts.parse_docx import extract_text_from_docx


class TestCleanText:
    def test_removes_urls(self):
        assert 'https://example.com' not in clean_resume_text('visit https://example.com today')

    def test_removes_email(self):
        assert '@' not in clean_resume_text('contact john@example.com please')

    def test_removes_phone(self):
        result = clean_resume_text('call me at 9876543210')
        assert '9876543210' not in result

    def test_preserves_unicode_names(self):
        result = clean_resume_text('Applicant: Vansh Rajput')
        assert 'Vansh' in result
        assert 'Rajput' in result

    def test_preserves_accented_chars(self):
        # Intent: accented characters must survive cleaning (regression for the
        # old [^\x00-\x7F]+ strip that deleted non-ASCII names). Uses a
        # non-PII-labelled line because PII lines (Name:/Email:/Phone:...) are
        # deliberately removed to match models/train_model.py clean_text.
        result = clean_resume_text('José Müller — Machine Learning Engineer')
        assert 'José' in result
        assert 'Müller' in result

    def test_removes_pii_labelled_lines(self):
        # Training-parity behaviour: explicitly labelled identifying fields are
        # removed line-wise, exactly like models/train_model.py clean_text.
        result = clean_resume_text('Name: John Doe\nEmail: john@example.com\nPython Developer')
        assert 'John Doe' not in result
        assert 'john@example.com' not in result
        assert 'Python Developer' in result

    def test_collapses_whitespace(self):
        result = clean_resume_text('Python    Java     C++')
        assert '    ' not in result

    def test_empty_string(self):
        assert clean_resume_text('') == ''

    def test_none_handled(self):
        assert clean_resume_text(None) == ''


class TestParsePdf:
    def test_missing_file_returns_error(self):
        result = extract_text_from_pdf('/nonexistent/path/resume.pdf')
        assert 'Error' in result

    def test_returns_string(self):
        # With a real PDF this would return text; without, returns error string
        result = extract_text_from_pdf('/nonexistent/path/test.pdf')
        assert isinstance(result, str)


class TestParseDocx:
    def test_missing_file_returns_error(self):
        result = extract_text_from_docx('/nonexistent/path/resume.docx')
        assert 'Error' in result

    def test_returns_string(self):
        result = extract_text_from_docx('/nonexistent/path/test.docx')
        assert isinstance(result, str)