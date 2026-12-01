"""DOCX text extraction with candidate-data-safe logging and errors."""
from __future__ import annotations

import logging
import os

import docx

logger = logging.getLogger(__name__)


def extract_text_from_docx(docx_path: str) -> str:
    if not os.path.isfile(docx_path):
        return "Error: DOCX file is unavailable."

    try:
        document = docx.Document(docx_path)
        parts: list[str] = []

        for paragraph in document.paragraphs:
            value = paragraph.text.strip()
            if value:
                parts.append(value)

        for table in document.tables:
            for row in table.rows:
                for cell in row.cells:
                    for paragraph in cell.paragraphs:
                        value = paragraph.text.strip()
                        if value:
                            parts.append(value)

        for section in document.sections:
            for header_footer in (
                section.header,
                section.footer,
                section.even_page_header,
                section.even_page_footer,
                section.first_page_header,
                section.first_page_footer,
            ):
                if header_footer is None:
                    continue
                for paragraph in header_footer.paragraphs:
                    value = paragraph.text.strip()
                    if value:
                        parts.append(value)

        result = "\n".join(parts)
        logger.debug("DOCX text extraction completed; extracted %d characters", len(result))
        return result if result else "Error: No extractable text was found in this DOCX file."
    except Exception as exc:
        logger.error("DOCX parsing failed (%s)", type(exc).__name__)
        return "Error: DOCX could not be processed."


if __name__ == "__main__":
    import sys

    path = sys.argv[1] if len(sys.argv) > 1 else "../data/raw/sample_resume.docx"
    extracted = extract_text_from_docx(path)
    if extracted.startswith("Error:"):
        print(extracted)
    else:
        print(f"DOCX extraction completed. Characters extracted: {len(extracted)}")
