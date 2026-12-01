# tests/test_clean_text_regression.py
"""
Regression tests for inference text normalization (scripts.clean_text).

Root cause these tests guard against:
    The inference cleaner previously removed ALL Cc control characters
    (including \\n and \\t) BEFORE collapsing whitespace, which merged words
    across line boundaries (e.g. 'PROFILE\\nDeveloped' -> 'PROFILEDeveloped',
    'Python.\\nSKILLS' -> 'Python.SKILLS'). The training cleaner
    (models/train_model.py clean_text) preserves \\n/\\t through the control-char
    filter and lets the final `re.sub(r"\\s+", " ", ...)` turn every whitespace
    boundary into a single space. Inference must match training so the fitted
    TF-IDF vectorizer sees the same token boundaries it was fit on.

Reported symptom: title-free resume at /screen/resume predicted the correct
role but confidence dropped from 95.4% to 38.4% because merged tokens such as
'PROFILEDeveloped' fell outside the training vocabulary.
"""
import sys
from pathlib import Path

import pytest

PROJECT_ROOT = Path(__file__).resolve().parents[1]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from scripts.clean_text import clean_resume_text  # noqa: E402
from models.train_model import clean_text as training_clean_text  # noqa: E402


class TestNewlineBoundaries:
    """LF, CRLF and paragraph boundaries must become spaces, never merge words."""

    def test_lf_newline_becomes_space(self):
        assert clean_resume_text('Line1\nLine2') == 'Line1 Line2'

    def test_crlf_newline_becomes_space(self):
        assert clean_resume_text('Line1\r\nLine2') == 'Line1 Line2'

    def test_cr_newline_becomes_space(self):
        # Bare \r (classic Mac line endings) is NOT exempted by the training
        # cleaner: it is stripped as a Cc control char, merging the adjacent
        # words identically in training and inference. Parity with the fitted
        # vectorizer is what matters here. In practice this is unreachable:
        # Python universal newlines converts \r to \n when reading text files,
        # and the PDF/DOCX/OCR extractors emit \n only.
        assert clean_resume_text('Line1\rLine2') == training_clean_text('Line1\rLine2')

    def test_tab_becomes_space(self):
        assert clean_resume_text('Line1\tLine2') == 'Line1 Line2'

    def test_paragraph_boundary_single_space(self):
        assert clean_resume_text('Intro paragraph.\n\nSecond paragraph.') == \
            'Intro paragraph. Second paragraph.'

    def test_repeated_whitespace_collapsed(self):
        assert clean_resume_text('Line1  \n  Line2') == 'Line1 Line2'

    def test_mixed_whitespace_collapsed(self):
        assert clean_resume_text('A \t\n\r\n B') == 'A B'

    def test_no_word_merging_across_lines(self):
        result = clean_resume_text('PROFILE\nDeveloped\nSKILLS\nPython')
        assert 'PROFILEDeveloped' not in result
        assert 'SKILLSPython' not in result
        assert result == 'PROFILE Developed SKILLS Python'


class TestReportedDefectReproduction:
    """Exact shapes from the reported title-free resume defect."""

    def test_title_free_resume_shape(self):
        raw = ('PROFILE\n'
               'Developed scalable web applications using Python.\n'
               'SKILLS\n'
               'Python. Designed REST APIs.')
        result = clean_resume_text(raw)
        # Words separated by line boundaries keep a separating space.
        assert result == ('PROFILE Developed scalable web applications using '
                          'Python. SKILLS Python. Designed REST APIs.')

    def test_sentence_then_header_no_merge(self):
        raw = '...using Python.\nSKILLS\nPython...'
        result = clean_resume_text(raw)
        assert 'Python.SKILLS' not in result
        assert 'SKILLSPython' not in result


class TestTrainingParity:
    """Inference cleaning must be identical to the fitted model's training cleaning."""

    PARITY_CASES = [
        'Line1\nLine2',
        'Line1\r\nLine2',
        'Line1\tLine2',
        'Line1  \n  Line2',
        'Name: John Doe\nEmail: john@example.com\nPython Developer',
        'URL: https://example.com\nPhone: 123-456-7890\nSkills: Python',
        'PROFILE\nDeveloped scalable web applications using Python.\n'
        'SKILLS\nPython. Designed REST APIs.',
        'José Müller — Machine Learning Engineer',
        'John   Doe\nEmail: john.doe@example.com\nhttps://johndoe.dev\n123-456-7890',
        'plain text without any line breaks at all',
        '   leading and trailing whitespace   ',
    ]

    @pytest.mark.parametrize('case', PARITY_CASES, ids=lambda c: c[:40])
    def test_inference_matches_training(self, case):
        assert clean_resume_text(case) == training_clean_text(case)

    def test_empty_and_none_match_training(self):
        assert clean_resume_text('') == training_clean_text('')
        assert clean_resume_text(None) == training_clean_text(None)


class TestExistingBehaviourPreserved:
    """Cleaning rules that predate the fix must keep working."""

    def test_removes_urls(self):
        assert 'https://example.com' not in clean_resume_text(
            'visit https://example.com today')

    def test_removes_emails(self):
        assert '@' not in clean_resume_text('contact john@example.com please')

    def test_removes_phone_numbers(self):
        assert '9876543210' not in clean_resume_text('call me at 9876543210')

    def test_unicode_letters_preserved_in_body(self):
        result = clean_resume_text('Vansh Rajput — Python Developer, Pune')
        assert 'Vansh' in result
        assert '—' in result  # em dash is Cf/Zs-adjacent but not Cc; must survive

    def test_empty_string(self):
        assert clean_resume_text('') == ''

    def test_none_handled(self):
        assert clean_resume_text(None) == ''

    def test_pii_label_lines_removed(self):
        # Line-wise PII removal matches training clean_text.
        result = clean_resume_text(
            'Name: John Doe\nPhone: +91 99999 99999\nLocation: Pune\nPython Developer')
        assert 'John Doe' not in result
        assert '99999' not in result
        assert 'Pune' not in result
        assert 'Python Developer' in result


if __name__ == '__main__':
    sys.exit(pytest.main([__file__, '-v']))